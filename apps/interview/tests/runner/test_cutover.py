import asyncio
import os
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import httpx
import pytest

APP = Path(__file__).resolve().parents[2]
SERVER = APP.parent / "server"
sys.path.insert(0, str(APP / "scripts"))
sys.path.insert(0, str(SERVER / "tests"))

from history import HistoryConflict, import_history
from serve import configure_runtime


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    from server.settings import Settings

    for key in os.environ.copy():
        if key.startswith("FDE_") or key in {
            "GROQ_API_KEY",
            "LLM_MODEL",
            "LLM_PROVIDER",
        }:
            monkeypatch.delenv(key)
    monkeypatch.setitem(Settings.model_config, "env_file", SERVER / ".env.example")


def populate(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS interviews (id TEXT PRIMARY KEY, record TEXT NOT NULL)"
        )
        conn.executemany("INSERT INTO interviews VALUES (?,?)", records)


def read(path):
    with closing(sqlite3.connect(path)) as conn:
        return dict(conn.execute("SELECT id,record FROM interviews"))


def test_overlap_cutover_and_restart_preserve_local_changes(tmp_path):
    primary, secondary, target = (
        tmp_path / n for n in ("practice.db", "web.db", "new.db")
    )
    populate(primary, [("same", '{"v":1}'), ("practice", '{"v":2}')])
    populate(secondary, [("same", '{ "v":1}'), ("web", '{"v":3}')])
    sources = {"practice": primary, "web": secondary}
    import_history(target, sources)
    assert target.stat().st_mode & 0o777 == 0o600
    assert read(target) == {"same": '{"v":1}', "practice": '{"v":2}', "web": '{"v":3}'}
    with closing(sqlite3.connect(target)) as conn, conn:
        conn.execute("DELETE FROM interviews WHERE id='web'")
        conn.execute("UPDATE interviews SET record='{}' WHERE id='practice'")
    import_history(target, sources)
    assert read(target) == {"same": '{"v":1}', "practice": "{}"}
    assert read(primary)["practice"] == '{"v":2}'
    assert "web" in read(secondary)


def test_conflicting_id_rolls_back_both_sources(tmp_path):
    primary, secondary, target = (
        tmp_path / n for n in ("practice.db", "web.db", "new.db")
    )
    populate(target, [("keep", '{"v":0}')])
    populate(primary, [("new", '{"v":1}')])
    populate(secondary, [("keep", '{"v":2}')])
    with pytest.raises(HistoryConflict):
        import_history(target, {"practice": primary, "web": secondary})
    assert read(target) == {"keep": '{"v":0}'}
    assert read(primary) == {"new": '{"v":1}'}
    assert read(secondary) == {"keep": '{"v":2}'}


def test_selected_db_bypasses_migration_and_preserves_explicit_provider(
    tmp_path, monkeypatch
):
    import os

    app = tmp_path / "apps/interview"
    selected = tmp_path / "fixture.sqlite3"
    monkeypatch.setenv("FDE_INTERVIEW_DB_PATH", str(selected))
    monkeypatch.setenv("FDE_PROVIDER_ENV_FILE", str(tmp_path / "fixture.env"))
    configure_runtime(app)
    assert not app.exists()
    assert os.environ["FDE_INTERVIEW_DB_PATH"] == str(selected)
    assert os.environ["FDE_PROVIDER_ENV_FILE"] == str(tmp_path / "fixture.env")
    assert os.environ["FDE_PROFILE_CATALOG_SCOPE"] == "all"


def test_existing_result_is_available_over_http_without_generation(
    tmp_path, monkeypatch
):
    from server.api.contracts import ReflectionSubmit
    from server.interview_sessions import InterviewSessions
    from server.main import app
    from server.model_gateway import get_model_gateway
    from test_supervisor_feedback import SupervisorModel, completed

    calls = []

    def reject_model():
        calls.append("requested")
        raise AssertionError("Reading a stored result must not request a model")

    async def scenario():
        old_db, target = tmp_path / "previous.sqlite3", tmp_path / "unified.sqlite3"
        source = InterviewSessions(db_path=old_db)
        ident = await completed(source)
        source.reflect(ident, ReflectionSubmit(items=[]))
        source.generate_feedback(ident, SupervisorModel())
        async with asyncio.timeout(5):
            while source.result(ident).final_feedback.status == "generating":
                await asyncio.sleep(0)
        expected = source.result(ident).model_dump(mode="json")
        assert expected["final_feedback"]["status"] == "ready"
        await source.close()
        import_history(target, {"web": old_db})
        monkeypatch.setenv("FDE_INTERVIEW_DB_PATH", str(target))
        monkeypatch.setitem(app.dependency_overrides, get_model_gateway, reject_model)
        monkeypatch.delattr(app.state, "interviews", raising=False)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            assert (await client.get("/api/interviews")).json()[0][
                "interview_id"
            ] == ident
            result = (await client.get(f"/api/interviews/{ident}/result")).json()
            export = (await client.get(f"/api/interviews/{ident}/export")).json()
            assert result == expected == export["result"]
            assert export["interview_id"] == ident
            assert (
                result["final_feedback"]["content"]["reviews"][0]["evidence"][0][
                    "quote"
                ]
                in result["submitted_answers"][0]["text"]
            )
            assert not calls
        await app.state.interviews.close()
        del app.state.interviews

    asyncio.run(scenario())


def test_default_paths_across_cutover_and_existing_private_settings(
    tmp_path, monkeypatch
):
    from server.settings import Settings

    apps = tmp_path / "apps"
    app = apps / "interview"
    app.mkdir(parents=True)
    old = apps / "practice"
    old_server = apps / "server"
    web_db = old_server / "data/configured-web.sqlite3"
    populate(web_db, [("web", '{"status":"completed"}')])
    populate(old / "var/interviews.sqlite3", [("practice", '{"status":"completed"}')])
    old_env = old / ".env"
    old_env.write_text("GROQ_API_KEY=synthetic-only")
    server_env = old_server / ".env"
    server_env.write_text(
        (SERVER / ".env.example").read_text()
        + "\nFDE_INTERVIEW_DB_PATH=data/configured-web.sqlite3\n"
    )
    monkeypatch.setitem(Settings.model_config, "env_file", server_env)
    configure_runtime(app)
    new_db = app / "var/interviews.sqlite3"
    assert os.environ["FDE_INTERVIEW_DB_PATH"] == str(new_db)
    assert set(read(new_db)) == {"practice", "web"}
    assert os.environ["FDE_PROVIDER_ENV_FILE"] == str(old_env)
    for name in ("FDE_INTERVIEW_DB_PATH", "FDE_PROVIDER_ENV_FILE"):
        monkeypatch.delenv(name)
    new_env = app / ".env"
    new_env.write_text("GROQ_API_KEY=synthetic-existing")
    configure_runtime(app)
    assert os.environ["FDE_PROVIDER_ENV_FILE"] == str(new_env)
    assert new_env.read_text() == "GROQ_API_KEY=synthetic-existing"
    assert old_env.read_text() == "GROQ_API_KEY=synthetic-only"


def test_concurrent_first_launch_imports_committed_wal_once(tmp_path):
    old, target = tmp_path / "web.db", tmp_path / "new.db"
    populate(old, [("first", "{}")])
    with closing(sqlite3.connect(old)) as live_writer:
        live_writer.execute("PRAGMA journal_mode=WAL")
        live_writer.execute("PRAGMA wal_autocheckpoint=0")
        live_writer.execute("INSERT INTO interviews VALUES ('second','{}')")
        live_writer.commit()
        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [
                pool.submit(import_history, target, {"web": old}) for _ in range(2)
            ]
            for attempt in attempts:
                attempt.result(timeout=10)
        assert read(target) == {"first": "{}", "second": "{}"}
        with closing(sqlite3.connect(target)) as conn:
            assert conn.execute(
                "SELECT source FROM imported_interview_stores"
            ).fetchall() == [("web",)]
