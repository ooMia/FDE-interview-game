"""Transient faults preserve the interview and exact confirmed input."""

import asyncio

import pytest
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit
from server.interview_sessions import InterviewSessions
from server.ollama_gateway import OllamaCallError
from server.ollama_types import ErrorCode, ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit


class FlakyModel(Model):
    failures: int = 0
    code: ErrorCode = "overloaded"

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        if self.failures:
            self.failures -= 1
            raise OllamaCallError(self.code, "safe", retryable=True)
        return await super().chat(body)


@pytest.mark.parametrize(
    "code", ["overloaded", "connection", "timeout", "host_resolution", "invalid_output"]
)
def test_temporary_outage_does_not_force_interrupt(code: ErrorCode) -> None:
    async def run() -> None:
        manager, model = (
            (
                InterviewSessions(retry_delay=0)
                if hasattr(InterviewSessions, "retry")
                else InterviewSessions()
            ),
            FlakyModel(),
        )
        model.code = code
        model.failures = 10
        ident = manager.create(profile(), body(), model).interview_id
        paused = await settled(manager, ident)
        assert paused.status == "ready"
        assert paused.last_error and paused.last_error.retryable
        assert paused.last_error.code == code
        model.failures = 0
        manager.retry(ident)
        manager.retry(ident)  # duplicate delivery cannot start another operation
        ready = await settled(manager, ident)
        assert ready.current_question and ready.last_error is None
        model.failures = 10
        answer = AnswerSubmit(
            submission_id="exact",
            question_id=ready.current_question.question_id,
            text="  원문\n그대로 보존합니다.  ",
            input_mode="manual",
        )
        manager.submit(ident, answer)
        paused = await settled(manager, ident)
        assert paused.status == "ready" and len(paused.submitted_answers) == 1
        model.failures = 0
        manager.retry(ident)
        done = await settled(manager, ident)
        assert done.status == "completed"
        result = manager.result(ident)
        assert len(result.submitted_answers) == len(result.decisions) == 1
        assert result.submitted_answers[0].text == answer.text
        await manager.close()

    asyncio.run(run())


def test_transient_errors_then_success_and_user_stop_during_backoff() -> None:
    async def run() -> None:
        manager, model = (
            (
                InterviewSessions(retry_delay=0)
                if hasattr(InterviewSessions, "retry")
                else InterviewSessions()
            ),
            FlakyModel(),
        )
        model.failures = 2
        ident = manager.create(profile(), body(), model).interview_id
        ready = await settled(manager, ident)
        assert ready.status == "ready" and ready.current_question
        await manager.close()
        manager, model = InterviewSessions(retry_delay=60), FlakyModel()
        model.failures = 10
        ident = manager.create(profile(), body(), model).interview_id
        await asyncio.sleep(0)
        manager.interrupt(ident)
        await asyncio.sleep(0)
        assert manager.get(ident).status == "interrupted"
        await manager.close()

    asyncio.run(run())


def test_retry_http_endpoint_preserves_session_and_deduplicates_inflight_request() -> (
    None
):
    import httpx

    from server.api.interviews import get_sessions
    from server.main import app

    async def run() -> None:
        manager, model = InterviewSessions(retry_delay=0), FlakyModel()
        model.failures = 10
        ident = manager.create(profile(), body(), model).interview_id
        await settled(manager, ident)
        old = app.dependency_overrides.copy()
        app.dependency_overrides[get_sessions] = lambda: manager
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                model.failures = 0
                model.gate = asyncio.Event()
                path = f"/api/interviews/{ident}/retry"
                first = await client.post(path)
                second = await client.post(path)
                assert first.status_code == second.status_code == 202
                assert (
                    first.json()["interview_id"]
                    == second.json()["interview_id"]
                    == ident
                )
                await asyncio.sleep(0)
                assert len(model.requests) == 1
                model.gate.set()
                assert (await settled(manager, ident)).current_question
                assert (await client.post(path)).status_code == 409
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(old)
            await manager.close()

    asyncio.run(run())


def test_context_overflow_preserves_session_without_pointless_automatic_retry() -> None:
    async def run() -> None:
        manager, model = InterviewSessions(retry_delay=0), FlakyModel()
        model.code = "context_limit"
        model.failures = 10
        ident = manager.create(profile(), body(), model).interview_id
        paused = await settled(manager, ident)
        assert paused.status == "ready"
        assert paused.last_error and paused.last_error.code == "context_limit"
        assert model.failures == 9
        assert not paused.submitted_answers
        await manager.close()

    asyncio.run(run())
