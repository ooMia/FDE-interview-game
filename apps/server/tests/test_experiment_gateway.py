"""Timeout, upstream failure and resource lifetime at the real HTTP boundary."""

import asyncio
import threading
from typing import Never

import httpx
import pytest

from server.ollama_gateway import OllamaCallError, OllamaGateway
from server.ollama_types import ExperimentRequest
from server.settings import get_settings

pytestmark = pytest.mark.integration


def body() -> ExperimentRequest:
    return ExperimentRequest.model_validate(
        {
            "request_id": "r1",
            "request": {"model": "example", "messages": [], "format": {}},
        }
    )


def response() -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "model": "example",
            "done": True,
            "done_reason": "stop",
            "message": {"role": "assistant", "content": "{}"},
        },
    )


@pytest.mark.parametrize(
    "status,content,code,retryable",
    [
        (404, "{}", "model_missing", False),
        (429, "{}", "overloaded", True),
        (503, "{}", "overloaded", True),
        (400, '{"error":"private"}', "upstream_error", False),
        (
            400,
            '{"error":"the prompt is longer than the context length"}',
            "context_limit",
            False,
        ),
        (200, '{"error":"private"}', "upstream_error", False),
        (200, "[]", "invalid_output", False),
        (200, "{broken", "invalid_output", False),
    ],
)
def test_chat_upstream_failures(
    status: int, content: str, code: str, retryable: bool
) -> None:
    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(
            lambda _: httpx.Response(status, content=content)
        ),
    )
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway.chat(body()))
    assert caught.value.code == code
    assert caught.value.request_id == "r1"
    assert caught.value.retryable is retryable
    assert "private" not in caught.value.message


@pytest.mark.parametrize(
    "error,code",
    [
        (httpx.ReadTimeout("private"), "timeout"),
        (httpx.ConnectError("private"), "connection"),
    ],
)
def test_chat_transport_failures(error: httpx.TransportError, code: str) -> None:
    def handle(request: httpx.Request) -> Never:
        raise error

    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(handle),
    )
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway.chat(body()))
    assert caught.value.code == code
    assert caught.value.request_id == "r1"


@pytest.mark.parametrize(
    "phase",
    ["resolver", "http", "decode", "validation", "success", "invalid_output", "cancel"],
)
def test_deadline_and_client_cleanup(
    phase: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server.experiment_response import parse_experiment_response as original_parse
    from server.ollama_types import ExperimentResult

    release = threading.Event()
    closed: list[bool] = []
    entered_http = asyncio.Event()
    original_json = httpx.Response.json
    loop_thread = threading.get_ident()

    def decode(response: httpx.Response) -> object:
        assert threading.get_ident() != loop_thread, "Wire decoding must run off-loop"
        release.wait(1)
        return original_json(response)

    if phase == "decode":
        monkeypatch.setattr(httpx.Response, "json", decode)

    def resolve() -> str:
        if phase == "resolver":
            release.wait(1)
        return "http://synthetic"

    def parse(
        payload: dict[str, object], request: ExperimentRequest
    ) -> ExperimentResult:
        release.wait(1)
        return original_parse(payload, request)

    if phase == "validation":
        monkeypatch.setattr(
            "server.ollama_gateway.parse_experiment_response",
            parse,
        )

    class Transport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            assert request.extensions["timeout"] == {
                "connect": 0.03,
                "read": 0.03,
                "write": 0.03,
                "pool": 0.03,
            }
            entered_http.set()
            if phase in ("http", "cancel"):
                await asyncio.Event().wait()
            if phase == "invalid_output":
                return httpx.Response(200, content="bad")
            return response()

        async def aclose(self) -> None:
            closed.append(True)

    settings = get_settings().model_copy(
        update={"ollama_generation_timeout_seconds": 0.03}
    )
    gateway = OllamaGateway(settings, resolver=resolve, transport=Transport())

    async def run() -> None:
        try:
            if phase == "success":
                assert (await gateway.chat(body())).value == {}
            elif phase == "cancel":
                task = asyncio.create_task(gateway.chat(body()))
                await entered_http.wait()
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            else:
                with pytest.raises(OllamaCallError) as caught:
                    await gateway.chat(body())
                assert caught.value.code == (
                    "invalid_output" if phase == "invalid_output" else "timeout"
                )
                assert caught.value.request_id == "r1"
        finally:
            release.set()

    asyncio.run(run())
    assert closed == ([] if phase == "resolver" else [True])
