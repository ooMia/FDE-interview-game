"""Real route and gateway integration with HTTP replaced at transport boundary."""

from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from server.ollama_gateway import OllamaGateway, get_ollama_gateway
from server.settings import get_settings

pytestmark = pytest.mark.integration


@pytest.fixture
def client() -> Iterator[TestClient]:
    from server.main import app

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={"models": [{"model": "team/model:q4", "name": "team/model:q4"}]},
            )
        if b"missing" in request.content:
            return httpx.Response(404, json={"error": "private"})
        return httpx.Response(
            200, json={"details": {}, "model_info": {}, "capabilities": ["completion"]}
        )

    app.dependency_overrides[get_ollama_gateway] = lambda: OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(respond),
    )
    try:
        with TestClient(app) as value:
            yield value
    finally:
        app.dependency_overrides.pop(get_ollama_gateway, None)


def test_model_routes_return_provider_data(client: TestClient) -> None:
    response = client.get("/api/models")
    assert response.status_code == 200
    assert response.json()["models"][0]["model"] == "team/model:q4"
    response = client.post("/api/models/show", json={"model": "team/model:q4"})
    assert response.status_code == 200
    assert response.json()["capabilities"] == ["completion"]


def test_missing_model_returns_safe_api_error(client: TestClient) -> None:
    response = client.post("/api/models/show", json={"model": "missing"})
    assert response.status_code == 404
    assert response.json() == {
        "code": "model_missing",
        "message": "Model was not found.",
        "request_id": None,
        "retryable": False,
    }


def test_model_openapi_and_invalid_input(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for path, method in [("/api/models", "get"), ("/api/models/show", "post")]:
        responses = paths[path][method]["responses"]
        assert "501" not in responses
        for status in ("200", "502", "503", "504"):
            assert "schema" in responses[status]["content"]["application/json"]
    assert client.post("/api/models/show", json={}).status_code == 422


@pytest.mark.parametrize(
    "code,status,retryable",
    [
        ("host_resolution", 503, True),
        ("connection", 503, True),
        ("timeout", 504, True),
        ("model_missing", 404, False),
        ("overloaded", 503, True),
        ("upstream_error", 502, False),
        ("invalid_output", 502, False),
    ],
)
@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/api/models", None),
        ("POST", "/api/models/show", {"model": "synthetic"}),
    ],
)
def test_error_contract_on_both_model_routes(
    code: str,
    status: int,
    retryable: bool,
    method: str,
    path: str,
    body: dict[str, str] | None,
) -> None:
    from typing import cast

    from server.main import app
    from server.ollama_gateway import OllamaCallError
    from server.ollama_types import ErrorCode

    def unavailable() -> OllamaGateway:
        raise OllamaCallError(
            cast(ErrorCode, code),
            "Safe synthetic failure.",
            retryable=retryable,
            request_id="r1",
        )

    app.dependency_overrides[get_ollama_gateway] = unavailable
    try:
        with TestClient(app) as client:
            response = client.request(method, path, json=body)
        assert response.status_code == status
        assert response.json() == {
            "code": code,
            "message": "Safe synthetic failure.",
            "request_id": "r1",
            "retryable": retryable,
        }
    finally:
        app.dependency_overrides.pop(get_ollama_gateway, None)
