"""Explicit restart recovery preserves confirmed input and resume idempotency."""

import asyncio
from pathlib import Path

import httpx
import pytest
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit
from server.interview_sessions import InterviewSessions

pytestmark = pytest.mark.integration


def test_restart_resume_http_reuses_the_original_answer_once(tmp_path: Path) -> None:
    async def run() -> None:
        from server.api.interviews import get_sessions
        from server.main import app
        from server.ollama_gateway import get_ollama_gateway

        db = tmp_path / "interviews.sqlite3"
        first, blocked = InterviewSessions(db_path=db), Model()
        ident = first.create(
            profile(),
            body().model_copy(update={"profile_id": profile().profile_id}),
            blocked,
        ).interview_id
        ready = await settled(first, ident)
        assert ready.current_question
        blocked.gate = asyncio.Event()
        original = "  재시작 전에 전송한 원문\n"
        first.submit(
            ident,
            AnswerSubmit(
                submission_id="fixed",
                question_id=ready.current_question.question_id,
                text=original,
                input_mode="manual",
            ),
        )
        await asyncio.sleep(0)
        await first.close()
        second, model = InterviewSessions(db_path=db), Model()
        assert second.get(ident).status == "interrupted"
        assert not model.requests
        old = app.dependency_overrides.copy()
        app.dependency_overrides[get_sessions] = lambda: second
        app.dependency_overrides[get_ollama_gateway] = lambda: model
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as c:
                path = f"/api/interviews/{ident}/resume"
                resumed = await c.post(path, json={"request_id": "resume-once"})
                assert resumed.status_code == 202, resumed.text
                assert (await settled(second, ident)).status == "completed"
                result = second.result(ident)
                assert len(result.submitted_answers) == len(result.decisions) == 1
                assert result.submitted_answers[0].text == original
                assert len(model.requests) == 1
                assert (
                    await c.post(path, json={"request_id": "resume-once"})
                ).status_code == 202
                assert len(model.requests) == 1
                assert (
                    await c.post(path, json={"request_id": "another"})
                ).status_code == 409
                await second.close()
                third = InterviewSessions(db_path=db)
                assert third.get(ident).status == "completed"
                await third.close()
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(old)
            await second.close()

    asyncio.run(run())


def test_unanswered_checkpoint_resumes_without_inference_and_reflection_seals_it(
    tmp_path: Path,
) -> None:
    from server.api.contracts import ReflectionSubmit
    from server.interview_sessions import InterviewOperationError

    async def run() -> None:
        path = tmp_path / "unanswered.sqlite3"
        first = InterviewSessions(db_path=path)
        ident = first.create(profile(), body(), Model()).interview_id
        ready = await settled(first, ident)
        await first.close()
        second, model = InterviewSessions(db_path=path), Model()
        assert second.get(ident).status == "interrupted"
        resumed = second.resume(ident, "one", model)
        assert resumed.current_question == ready.current_question
        assert resumed.questions == ready.questions
        assert resumed.regular_question_count == 1
        assert not model.requests
        second.interrupt(ident)
        second.reflect(ident, ReflectionSubmit(items=[]))
        with pytest.raises(InterviewOperationError):
            second.resume(ident, "new", model)
        await second.close()

    asyncio.run(run())
