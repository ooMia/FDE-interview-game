"""Routing policy is independent from real external models."""

import asyncio

import pytest

from server.model_gateway import ModelGatewayError
from server.ollama_gateway import OllamaCallError
from server.ollama_types import ErrorCode, ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit


def body() -> ExperimentRequest:
    return ExperimentRequest.model_validate(
        {
            "request_id": "synthetic-request",
            "request": {"model": "local-model", "messages": [], "format": {}},
        }
    )


class Model:
    def __init__(self, name: str, calls: list[str], error: BaseException | None = None):
        self.name, self.calls, self.error = name, calls, error

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        self.calls.append(self.name)
        if self.error:
            raise self.error
        return ExperimentResult(
            request_id=body.request_id, value={}, content="{}", raw_response={}
        )


def routing(primary: Model, fallback: Model | None):
    from server.model_gateway import ModelGateway

    return ModelGateway(primary, fallback, fallback_model="groq-model")


def test_primary_success_never_calls_fallback_and_records_execution() -> None:
    calls: list[str] = []
    result = asyncio.run(
        routing(Model("ollama", calls), Model("groq", calls)).chat(body())
    )
    assert calls == ["ollama"]
    assert result.execution is not None
    assert result.execution.provider == "ollama"
    assert result.execution.model == "local-model"
    assert result.execution.fallback_reason is None
    assert len(result.execution.attempts) == 1
    assert result.execution.attempts[0].duration_ms >= 0


@pytest.mark.parametrize(
    "code",
    [
        "connection",
        "host_resolution",
        "timeout",
        "overloaded",
        "model_missing",
        "upstream_error",
    ],
)
def test_eligible_primary_failure_uses_one_fallback(code: ErrorCode) -> None:
    calls: list[str] = []
    result = asyncio.run(
        routing(
            Model("ollama", calls, OllamaCallError(code, "synthetic")),
            Model("groq", calls),
        ).chat(body())
    )
    assert calls == ["ollama", "groq"]
    assert result.execution is not None
    assert result.execution.provider == "groq"
    assert result.execution.model == "groq-model"
    assert result.execution.fallback_reason == code
    assert [a.status for a in result.execution.attempts] == ["failed", "succeeded"]


@pytest.mark.parametrize(
    "error",
    [
        OllamaCallError("context_limit", "synthetic"),
        OllamaCallError("invalid_output", "synthetic"),
        asyncio.CancelledError(),
    ],
)
def test_capacity_invalid_output_and_cancellation_never_fallback(
    error: BaseException,
) -> None:
    calls: list[str] = []
    with pytest.raises(type(error)):
        asyncio.run(
            routing(Model("ollama", calls, error), Model("groq", calls)).chat(body())
        )
    assert calls == ["ollama"]


def test_fallback_failure_has_attempt_trace_and_no_retry() -> None:
    calls: list[str] = []
    with pytest.raises(ModelGatewayError) as caught:
        asyncio.run(
            routing(
                Model("ollama", calls, OllamaCallError("connection", "synthetic")),
                Model("groq", calls, OllamaCallError("rate_limit", "synthetic")),
            ).chat(body())
        )
    assert calls == ["ollama", "groq"]
    execution = caught.value.execution
    assert execution.provider == "groq"
    assert [a.error_code for a in execution.attempts] == ["connection", "rate_limit"]


def test_invalid_schema_is_rejected_before_any_provider() -> None:
    from server.experiment_response import InvalidExperimentSchema

    calls: list[str] = []
    request = body()
    request.request.format = {"$ref": "https://example.invalid/schema"}
    with pytest.raises(InvalidExperimentSchema):
        asyncio.run(routing(Model("ollama", calls), Model("groq", calls)).chat(request))
    assert calls == []
