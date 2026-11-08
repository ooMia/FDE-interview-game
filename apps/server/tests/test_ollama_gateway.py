"""Provider boundary tests use synthetic HTTP, never a Windows host."""

import asyncio
import json
import threading

import httpx
import pytest

from server.api.contracts import ModelShowRequest
from server.ollama_gateway import OllamaCallError, OllamaGateway
from server.ollama_host import HostResolutionError
from server.settings import get_settings

pytestmark = pytest.mark.unit


def test_list_resolves_off_loop_on_each_request_and_accepts_empty() -> None:
    caller = threading.get_ident()
    resolutions: list[int] = []

    def resolve() -> str:
        resolutions.append(threading.get_ident())
        return "http://synthetic:11434"

    def respond(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "http://synthetic:11434/api/tags"
        assert request.method == "GET"
        return httpx.Response(200, json={"models": []})

    gateway = OllamaGateway(
        get_settings(), resolver=resolve, transport=httpx.MockTransport(respond)
    )

    async def run() -> None:
        assert (await gateway.list_models()).models == []
        assert (await gateway.list_models()).models == []

    asyncio.run(run())
    assert len(resolutions) == 2
    assert all(thread != caller for thread in resolutions)


def test_show_preserves_model_name_and_extension_metadata() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/api/show"
        assert json.loads(request.content) == {"model": "team/model:q4"}
        return httpx.Response(
            200,
            json={
                "model_info": {},
                "details": {"family": "gemma"},
                "capabilities": ["completion"],
                "thinking": {"supported": True},
            },
        )

    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic:11434",
        transport=httpx.MockTransport(respond),
    )
    result = asyncio.run(gateway.show_model(ModelShowRequest(model="team/model:q4")))
    assert result.details is not None and result.details.family == "gemma"
    assert result.model_dump()["thinking"] == {"supported": True}
    assert result.model_dump()["capabilities"] == ["completion"]


@pytest.mark.parametrize(
    "status,payload,code",
    [
        (404, {}, "model_missing"),
        (429, {}, "overloaded"),
        (503, {}, "overloaded"),
        (400, {"error": "private"}, "upstream_error"),
        (200, {"error": "private"}, "upstream_error"),
        (200, [], "invalid_output"),
        (200, {}, "invalid_output"),
        (200, {"details": []}, "invalid_output"),
    ],
)
def test_show_classifies_provider_failures(
    status: int, payload: object, code: str
) -> None:
    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(lambda _: httpx.Response(status, json=payload)),
    )
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway.show_model(ModelShowRequest(model="example")))
    assert caught.value.code == code
    assert "private" not in str(caught.value)


@pytest.mark.parametrize(
    "payload", [{}, {"models": None}, {"models": {}}, {"models": [1]}]
)
def test_list_rejects_malformed_wire(payload: object) -> None:
    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload)),
    )
    with pytest.raises(OllamaCallError, match="Invalid"):
        asyncio.run(gateway.list_models())


@pytest.mark.parametrize(
    "exception,code",
    [
        (httpx.ConnectError("private"), "connection"),
        (httpx.ReadTimeout("private"), "timeout"),
    ],
)
def test_transport_failures(exception: httpx.RequestError, code: str) -> None:
    def respond(_: httpx.Request) -> httpx.Response:
        raise exception

    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(respond),
    )
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway.list_models())
    assert caught.value.code == code
    assert caught.value.retryable


def test_resolution_failure_never_attempts_http() -> None:
    def resolve() -> str:
        raise HostResolutionError("no_lan_address", "private")

    def respond(_: httpx.Request) -> httpx.Response:
        pytest.fail("HTTP attempted after resolution failure")

    gateway = OllamaGateway(
        get_settings(), resolver=resolve, transport=httpx.MockTransport(respond)
    )
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway.list_models())
    assert caught.value.code == "host_resolution"


@pytest.mark.parametrize(
    "mode", ["success", "invalid_json", "transport_error", "cancel", "redirect"]
)
def test_client_closes_on_every_exit(mode: str) -> None:
    class Transport(httpx.AsyncBaseTransport):
        closed = False

        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            if mode == "transport_error":
                raise httpx.ConnectError("private")
            if mode == "cancel":
                raise asyncio.CancelledError
            if mode == "invalid_json":
                return httpx.Response(200, content=b"not json")
            if mode == "redirect":
                return httpx.Response(
                    307, headers={"location": "http://other/api/tags"}
                )
            return httpx.Response(200, json={"models": []})

        async def aclose(self) -> None:
            self.closed = True

    transport = Transport()
    gateway = OllamaGateway(
        get_settings(), resolver=lambda: "http://synthetic", transport=transport
    )
    if mode == "success":
        asyncio.run(gateway.list_models())
    elif mode == "cancel":
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(gateway.list_models())
    else:
        with pytest.raises(OllamaCallError) as caught:
            asyncio.run(gateway.list_models())
        assert (
            caught.value.code
            == {
                "transport_error": "connection",
                "invalid_json": "invalid_output",
                "redirect": "upstream_error",
            }[mode]
        )
    assert transport.closed


def test_invalid_compressed_body_is_invalid_output() -> None:
    def respond(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"content-encoding": "gzip"}, content=b"invalid gzip"
        )

    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(respond),
    )
    with pytest.raises(OllamaCallError) as caught:
        asyncio.run(gateway.list_models())
    assert caught.value.code == "invalid_output"
