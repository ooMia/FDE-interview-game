"""Local practice exposes catalog breadth and preserves each session's choices."""

import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit, InterviewCreate, ReflectionSubmit
from server.api.interviews import get_sessions
from server.interview_sessions import InterviewSessions
from server.model_gateway import get_model_gateway
from server.ollama_types import ExperimentRequest, ExperimentResult, ModelConfig
from server.profile_catalog import ProfileCatalogError, load_profiles
from server.settings import Settings, get_settings
from server.supervisor_feedback import SYSTEM
from server.supervisor_feedback import request as feedback_request

pytestmark = pytest.mark.integration


def test_all_catalog_scope_includes_references_but_not_excluded_files(
    profile_tree: Path,
) -> None:
    extra = profile_tree / "profiles/excluded-only.json"
    extra.write_text(
        (profile_tree / "profiles/sample-a.json")
        .read_text()
        .replace("sample-a", "excluded-only")
    )
    assert [p.profile_id for p in load_profiles(profile_tree)] == [
        "sample-b",
        "sample-a",
    ]
    assert [
        p.profile_id for p in load_profiles(profile_tree, include_references=True)
    ] == ["sample-b", "sample-a", "reference-only"]


def test_all_scope_validates_reference_files_before_returning_any_profile(
    profile_tree: Path,
) -> None:
    (profile_tree / "profiles/reference-only.json").write_text("{invalid-synthetic")
    assert len(load_profiles(profile_tree)) == 2
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree, include_references=True)


def test_all_scope_includes_every_supplied_profile() -> None:
    root = Path(__file__).resolve().parents[3] / "content/jd-research"
    loaded = load_profiles(root, include_references=True)
    assert len(loaded) == 15
    assert {p.profile_id for p in loaded} == {
        path.stem for path in (root / "profiles").glob("*.json")
    }


def test_local_all_scope_lists_opens_and_starts_a_reference_profile(
    profile_tree: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from server.main import app

    monkeypatch.setenv("FDE_PROFILE_CONTENT_DIR", str(profile_tree))
    monkeypatch.setenv("FDE_PROFILE_CATALOG_SCOPE", "all")
    manager = InterviewSessions()
    overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_sessions] = lambda: manager
    app.dependency_overrides[get_model_gateway] = lambda: Model()
    try:
        with TestClient(app) as client:
            rows = client.get("/api/profiles")
            assert rows.status_code == 200
            assert [row["profile_id"] for row in rows.json()] == [
                "sample-b",
                "sample-a",
                "reference-only",
            ]
            assert client.get("/api/profiles/reference-only").status_code == 200
            payload = body(max_regular=1, max_followups=0).model_dump(mode="json")
            payload["profile_id"] = "reference-only"
            created = client.post("/api/interviews", json=payload)
            assert created.status_code == 202, created.text
            assert created.json()["profile_id"] == "reference-only"
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(overrides)
        asyncio.run(manager.close())


def test_catalog_scope_rejects_unknown_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert get_settings().profile_catalog_scope == "selected"
    monkeypatch.setenv("FDE_PROFILE_CATALOG_SCOPE", "folder-glob")
    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize(
    ("regular", "followups", "duration"), [(1, 0, 60), (3, 2, 900)]
)
def test_snapshot_and_reload_preserve_explicit_session_configuration(
    tmp_path: Path,
    regular: int,
    followups: int,
    duration: int,
) -> None:
    async def run() -> None:
        manager = InterviewSessions(db_path=tmp_path / "sessions.sqlite3")
        model = Model()
        model.gate = asyncio.Event()
        config = body(
            max_regular=regular,
            max_followups=followups,
            duration_seconds=duration,
            supervisor_style="challenger",
        )
        first = manager.create(profile(), config, model)
        expected = {
            "max_regular": regular,
            "max_followups": followups,
            "duration_seconds": duration,
            "context_policy": "full",
            "supervisor_style": "challenger",
        }
        assert first.model_dump(mode="json")["session_config"] == expected
        assert "materials_text" not in first.model_dump_json()
        await manager.close()
        reopened = InterviewSessions(db_path=tmp_path / "sessions.sqlite3")
        archived = reopened.get(first.interview_id)
        assert archived.status == "interrupted"
        assert archived.model_dump(mode="json")["session_config"] == expected
        await reopened.close()

    asyncio.run(run())


def test_legacy_snapshot_leaves_unknown_settings_unrecorded() -> None:
    async def run() -> None:
        manager, model = InterviewSessions(), Model()
        value = manager.create(profile(), body(), model).model_dump(mode="json")
        value.pop("session_config", None)
        from server.api.contracts import InterviewSnapshot

        restored = InterviewSnapshot.model_validate_json(json.dumps(value))
        assert restored.model_dump(mode="json")["session_config"] is None
        await manager.close()

    asyncio.run(run())


def test_supervisor_styles_change_emphasis_without_changing_evidence_or_axes() -> None:
    async def run() -> None:
        manager, model = InterviewSessions(), Model()
        ident = manager.create(
            profile(), body(max_regular=1, max_followups=0), model
        ).interview_id
        ready = await settled(manager, ident)
        assert ready.current_question is not None
        manager.submit(
            ident,
            AnswerSubmit(
                submission_id="a",
                question_id=ready.current_question.question_id,
                text="두 대안을 비교했고 측정 조건은 아직 미확인입니다.",
                input_mode="manual",
            ),
        )
        assert (await settled(manager, ident)).status == "completed"
        result = manager.reflect(ident, ReflectionSubmit(items=[]))
        config = ModelConfig(model="synthetic")
        requests = {
            style: feedback_request(
                result, profile(), config, "feedback", supervisor_style=style
            )
            for style in ("balanced", "coach", "challenger")
        }
        prompts = {
            style: value.request.messages[0].content
            for style, value in requests.items()
        }
        assert len(set(prompts.values())) == 3
        for value in requests.values():
            assert value.request.messages[0].content.startswith(SYSTEM)
            payload = json.loads(value.request.messages[-1].content)
            assert len(payload["context"]["answer_sources"]) == 1
            assert value.request.format == requests["balanced"].request.format
        assert "다음 작은 연습" in prompts["coach"]
        assert "반례" in prompts["challenger"]
        assert result.score is None
        await manager.close()

    asyncio.run(run())


def test_feedback_uses_the_saved_style_after_restart(tmp_path: Path) -> None:
    class FeedbackModel:
        def __init__(self) -> None:
            self.requests: list[ExperimentRequest] = []
            self.gate = asyncio.Event()

        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            self.requests.append(body)
            await self.gate.wait()
            raise AssertionError("This test does not need generated feedback")

    async def run() -> None:
        path = tmp_path / "interviews.sqlite3"
        manager, model = InterviewSessions(db_path=path), Model()
        ident = manager.create(
            profile(),
            body(max_regular=1, max_followups=0, supervisor_style="coach"),
            model,
        ).interview_id
        ready = await settled(manager, ident)
        assert ready.current_question is not None
        manager.submit(
            ident,
            AnswerSubmit(
                submission_id="a",
                question_id=ready.current_question.question_id,
                text="합성 답변에서 비교 조건을 확인했습니다.",
                input_mode="manual",
            ),
        )
        assert (await settled(manager, ident)).status == "completed"
        manager.reflect(ident, ReflectionSubmit(items=[]))
        await manager.close()
        restored = InterviewSessions(db_path=path)
        feedback_model = FeedbackModel()
        restored.generate_feedback(ident, feedback_model)
        await asyncio.sleep(0)
        assert len(feedback_model.requests) == 1
        assert (
            "다음 작은 연습" in feedback_model.requests[0].request.messages[0].content
        )
        assert (
            restored.get(ident).model_dump(mode="json")["session_config"][
                "supervisor_style"
            ]
            == "coach"
        )
        await restored.close()

    asyncio.run(run())


def test_supervisor_style_defaults_and_invalid_values() -> None:
    assert body().supervisor_style == "balanced"
    for invalid in ("hiring-score", "", None, 3):
        payload = body().model_dump(mode="json")
        payload["supervisor_style"] = invalid
        with pytest.raises(ValidationError):
            InterviewCreate.model_validate(payload)


def test_default_test_environment_cannot_enable_live_fallback() -> None:
    from server.provider_settings import get_provider_settings

    assert not get_provider_settings().groq_configured
