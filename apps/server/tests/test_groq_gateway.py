"""Synthetic Groq HTTP verifies provider conversion and local validation."""

import asyncio
import json
from collections.abc import Callable, Coroutine
from typing import Any

import httpx
import pytest

from server.groq_gateway import GroqGateway
from server.ollama_gateway import OllamaCallError
from server.ollama_types import ExperimentRequest

pytestmark = pytest.mark.unit


def body() -> ExperimentRequest:
    return ExperimentRequest.model_validate(
        {
            "request_id": "synthetic-request",
            "request": {
                "model": "local-model",
                "messages": [{"role": "user", "content": "합성 대화 원문 전체"}],
                "format": {
                    "type": "object",
                    "properties": {
                        "quote": {"type": "string", "minLength": 1},
                    },
                    "required": ["quote"],
                    "additionalProperties": False,
                },
                "options": {"num_predict": 10000},
            },
        }
    )


def gateway(
    respond: Callable[[httpx.Request], httpx.Response]
    | Callable[[httpx.Request], Coroutine[Any, Any, httpx.Response]],
    **settings: object,
) -> GroqGateway:
    from server.groq_gateway import GroqGateway
    from server.provider_settings import ProviderSettings

    return GroqGateway(
        ProviderSettings(GROQ_API_KEY="synthetic-key", **settings),
        transport=httpx.MockTransport(respond),
    )


def success(content: str = '{"quote":"합성 원문"}', reason: str = "stop"):
    return httpx.Response(
        200,
        json={
            "id": "synthetic-completion",
            "model": "openai/gpt-oss-20b",
            "choices": [
                {
                    "finish_reason": reason,
                    "message": {
                        "role": "assistant",
                        "content": content,
                    },
                }
            ],
        },
    )


def test_fixed_server_endpoint_schema_and_full_context() -> None:
    requests: list[dict] = []

    def respond(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer synthetic-key"
        requests.append(json.loads(request.content))
        return success()

    result = asyncio.run(gateway(respond).chat(body()))
    wire = requests[0]
    assert wire["model"] == "openai/gpt-oss-20b"
    assert wire["messages"][0]["content"] == "합성 대화 원문 전체"
    assert wire["response_format"]["json_schema"]["strict"] is True
    assert (
        wire["response_format"]["json_schema"]["schema"]["additionalProperties"]
        is False
    )
    assert wire["max_completion_tokens"] == 2048
    assert result.request_id == "synthetic-request"
    assert result.value == {"quote": "합성 원문"}
    assert "synthetic-key" not in result.model_dump_json()


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "authentication"),
        (403, "authentication"),
        (429, "rate_limit"),
        (503, "overloaded"),
        (404, "model_missing"),
    ],
)
def test_provider_failures_are_classified_without_raw_error(
    status: int, code: str
) -> None:
    calls = 0

    def respond(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status, json={"error": "synthetic-secret-body"})

    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway(respond).chat(body()))
    assert caught.value.code == code
    assert calls == 1
    assert "synthetic-secret-body" not in str(caught.value)
    if status == 429:
        assert not caught.value.retryable


@pytest.mark.parametrize(
    "content,reason",
    [
        ('{"quote":""}', "stop"),
        ('{"quote":"ok"}', "length"),
        ("{broken", "stop"),
        ('{"unexpected":"value"}', "stop"),
    ],
)
def test_unaccepted_structured_output_never_becomes_a_result(
    content: str, reason: str
) -> None:
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway(lambda _: success(content, reason)).chat(body()))
    assert caught.value.code == "invalid_output"


def test_oversized_context_is_rejected_without_truncation_or_http() -> None:
    def respond(_: httpx.Request) -> httpx.Response:
        pytest.fail("oversized content must not be sent")

    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway(respond, FDE_GROQ_MAX_INPUT_CHARACTERS=2).chat(body()))
    assert caught.value.code == "context_limit"


def test_cancelled_call_does_not_become_a_provider_error() -> None:
    async def respond(_: httpx.Request) -> httpx.Response:
        raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(gateway(respond).chat(body()))
