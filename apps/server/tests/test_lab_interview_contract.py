"""Live snapshots expose grounded decisions and sanitized provider provenance."""

import asyncio
import json

import pytest
from pydantic import ValidationError
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit, InterviewCreate, InterviewSnapshot
from server.interview_sessions import InterviewOperationError, InterviewSessions
from server.ollama_gateway import OllamaCallError
from server.ollama_types import (
    ErrorCode,
    ExperimentRequest,
    ExperimentResult,
    ProviderExecution,
)

pytestmark = pytest.mark.unit


def execution() -> ProviderExecution:
    return ProviderExecution.model_validate(
        {
            "provider": "groq",
            "model": "synthetic-fallback",
            "fallback_reason": "connection",
            "attempts": [
                {
                    "provider": "ollama",
                    "model": "synthetic",
                    "status": "failed",
                    "error_code": "connection",
                    "duration_ms": 1.0,
                },
                {
                    "provider": "groq",
                    "model": "synthetic-fallback",
                    "status": "succeeded",
                    "error_code": None,
                    "duration_ms": 2.0,
                },
            ],
        }
    )


def test_duration_limits_and_legacy_default() -> None:
    assert body().duration_seconds == 900
    for invalid in (59, 901):
        with pytest.raises(ValidationError):
            body(duration_seconds=invalid)
    assert (
        InterviewCreate.model_validate(
            body().model_dump(exclude={"duration_seconds"})
        ).duration_seconds
        == 900
    )


def test_snapshot_decision_and_execution_without_raw_provider_payload() -> None:
    class ExecutedModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            return (await super().chat(body)).model_copy(
                update={"execution": execution()}
            )

    async def run() -> None:
        sessions, model = InterviewSessions(), ExecutedModel()
        created = sessions.create(profile(), body(), model)
        ready = await settled(sessions, created.interview_id)
        assert ready.current_question
        original = "  합성 관찰 원문을 그대로 보존합니다.\n"
        sessions.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="trace",
                question_id=ready.current_question.question_id,
                text=original,
                input_mode="manual",
            ),
        )
        completed = await settled(sessions, created.interview_id)
        assert completed.decisions == sessions.result(created.interview_id).decisions
        assert completed.decisions[0].observed_quote in original
        assert len(completed.generation_trace) == 2
        trace = completed.generation_trace[-1]
        assert trace.execution and trace.execution.provider == "groq"
        assert set(trace.model_dump()) == {
            "request_id",
            "outcome",
            "execution",
            "metrics",
            "input_characters",
            "context_policy",
        }
        assert "raw_response" not in json.dumps(trace.model_dump())
        legacy = completed.model_dump(exclude={"decisions", "generation_trace"})
        assert InterviewSnapshot.model_validate(legacy).decisions == []
        await sessions.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "code,retryable",
    [
        ("authentication", False),
        ("provider_configuration", False),
        ("rate_limit", True),
    ],
)
def test_provider_policy_errors_do_not_auto_retry(
    code: ErrorCode, retryable: bool
) -> None:
    class FailingModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            self.requests.append(body)
            raise OllamaCallError(code, "safe provider failure", retryable=retryable)

    async def run() -> None:
        sessions, model = InterviewSessions(retry_delay=0), FailingModel()
        created = sessions.create(profile(), body(), model)
        failed = await settled(sessions, created.interview_id)
        assert len(model.requests) == 1
        assert failed.last_error and failed.last_error.code == code
        assert failed.last_error.retryable is retryable
        if not retryable:
            with pytest.raises(InterviewOperationError):
                sessions.retry(created.interview_id)
        await sessions.close()

    asyncio.run(run())


def test_groq_attempt_timeout_is_not_automatically_called_again() -> None:
    class Failure(OllamaCallError):
        execution: ProviderExecution

    class FailingModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            self.requests.append(body)
            exc = Failure("timeout", "safe timeout", retryable=True)
            exc.execution = execution()
            raise exc

    async def run() -> None:
        sessions, model = InterviewSessions(retry_delay=0), FailingModel()
        created = sessions.create(profile(), body(), model)
        failed = await settled(sessions, created.interview_id)
        assert len(model.requests) == 1
        assert failed.last_error and failed.last_error.retryable
        assert failed.generation_trace[0].execution
        assert failed.generation_trace[0].execution.provider == "groq"
        await sessions.close()

    asyncio.run(run())
