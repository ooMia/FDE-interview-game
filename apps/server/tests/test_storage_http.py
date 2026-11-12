"""Default HTTP service wiring uses the configured durable store."""

import asyncio
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from test_interview_sessions import Model, profile, settled

from server.api.profiles import get_profiles
from server.ollama_gateway import get_ollama_gateway

pytestmark = pytest.mark.integration


@pytest.fixture
def isolated_app() -> Iterator[FastAPI]:
    from server.main import app

    old = getattr(app.state, "interviews", None)
    overrides = app.dependency_overrides.copy()
    if hasattr(app.state, "interviews"):
        del app.state.interviews
    yield app
    app.dependency_overrides.clear()
    app.dependency_overrides.update(overrides)
    if hasattr(app.state, "interviews"):
        del app.state.interviews
    if old is not None:
        app.state.interviews = old


def test_http_history_export_and_delete_survive_service_restart(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_app: FastAPI,
) -> None:
    monkeypatch.setenv("FDE_INTERVIEW_DB_PATH", str(tmp_path / "interviews.sqlite3"))
    app = isolated_app
    app.dependency_overrides[get_profiles] = lambda: [profile()]
    app.dependency_overrides[get_ollama_gateway] = lambda: Model()

    async def scenario() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            start = await client.post(
                "/api/interviews",
                json={
                    "profile_id": profile().profile_id,
                    "materials_text": "합성 지원 자료",
                    "config": {"model": "synthetic"},
                },
            )
            assert start.status_code == 202
            ident = start.json()["interview_id"]
            ready = await settled(app.state.interviews, ident)
            assert ready.current_question
            response = await client.post(
                f"/api/interviews/{ident}/answers",
                json={
                    "submission_id": "original",
                    "question_id": ready.current_question.question_id,
                    "text": "비용과 복구 조건을 비교했습니다.",
                    "input_mode": "manual",
                },
            )
            assert response.status_code == 202
            await settled(app.state.interviews, ident)
            assert (
                await client.post(
                    f"/api/interviews/{ident}/reflections", json={"items": []}
                )
            ).status_code == 200
            await app.state.interviews.close()
            del app.state.interviews
            assert (await client.get("/api/interviews")).json()[0][
                "interview_id"
            ] == ident
            exported = (await client.get(f"/api/interviews/{ident}/export")).json()
            assert exported["storage"] == "local_sqlite"
            assert exported["result"]["reflection_submitted"] is True
            assert (
                exported["result"]["submitted_answers"][0]["text"]
                == "비용과 복구 조건을 비교했습니다."
            )
            assert (await client.post(f"/api/interviews/{ident}/delete")).json() == {
                "deleted": True
            }
            await app.state.interviews.close()
            del app.state.interviews
            assert (await client.get("/api/interviews")).json() == []
            assert (await client.get(f"/api/interviews/{ident}")).status_code == 404
            await app.state.interviews.close()

    asyncio.run(scenario())


def test_storage_error_is_visible_without_disclosing_local_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_app: FastAPI,
) -> None:
    database = tmp_path / "private.sqlite3"
    database.write_bytes(b"not a database")
    monkeypatch.setenv("FDE_INTERVIEW_DB_PATH", str(database))

    async def scenario() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=isolated_app), base_url="http://test"
        ) as client:
            result = await client.get("/api/interviews")
            assert result.status_code == 503
            assert result.json()["code"] == "storage_unavailable"
            assert str(tmp_path) not in result.text

    asyncio.run(scenario())
