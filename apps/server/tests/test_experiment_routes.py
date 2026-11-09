"""Real route/gateway/parser wiring; only the Ollama HTTP boundary is replaced."""

import copy
import json
from collections.abc import Iterator
from typing import TypedDict, cast

import httpx
import pytest
from fastapi.testclient import TestClient

from server.ollama_gateway import OllamaGateway, get_ollama_gateway
from server.settings import get_settings

pytestmark = pytest.mark.integration

type ClientState = tuple[TestClient, list[httpx.Request], dict[str, object]]


class ExperimentBody(TypedDict):
    request_id: str
    request: dict[str, object]
    expose_thinking: bool


@pytest.fixture
def client() -> Iterator[ClientState]:
    from server.main import app

    requests: list[httpx.Request] = []
    response: dict[str, object] = {
        "model": "example",
        "done": True,
        "done_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '{"reply":"ok"}',
            "thinking": "private",
        },
        "eval_count": 2,
        "extension": {"thinking": "nested", "keep": True},
    }

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=json.dumps(response))

    app.dependency_overrides[get_ollama_gateway] = lambda: OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(handle),
    )
    try:
        with TestClient(app) as value:
            yield value, requests, response
    finally:
        app.dependency_overrides.clear()


def body() -> ExperimentBody:
    return {
        "request_id": "r1",
        "expose_thinking": False,
        "request": {
            "model": "team/example:q4",
            "messages": [
                {"role": "system", "content": "synthetic instruction"},
                {"role": "user", "content": "synthetic question"},
                {"role": "assistant", "content": "synthetic prior answer"},
            ],
            "format": {
                "type": "object",
                "properties": {"reply": {"type": "string"}},
                "required": ["reply"],
                "additionalProperties": False,
            },
            "options": {"temperature": 0.0, "num_predict": 20},
            "keep_alive": 0,
        },
    }


@pytest.mark.parametrize("think", [None, False, "low"])
@pytest.mark.parametrize("expose", [False, True])
def test_chat_preserves_request_and_filters_thinking(
    client: ClientState, think: bool | str | None, expose: bool
) -> None:
    http, requests, raw = client
    payload = body()
    payload["expose_thinking"] = expose
    if think is not None:
        payload["request"]["think"] = think
    original = copy.deepcopy(raw)
    result = http.post("/api/experiments/chat", json=payload)
    assert result.status_code == 200, result.text
    value = result.json()
    assert value["value"] == {"reply": "ok"}
    assert value["content"] == '{"reply":"ok"}'
    assert value["metrics"]["eval_count"] == 2
    assert value["thinking"] == ("private" if expose else None)
    expected = copy.deepcopy(original)
    if not expose:
        del cast(dict[str, object], expected["message"])["thinking"]
        del cast(dict[str, object], expected["extension"])["thinking"]
    assert value["raw_response"] == expected
    assert raw == original
    sent = json.loads(requests[0].content)
    assert sent == {**payload["request"], "stream": False}
    # A second request carries exactly its own history.
    second = body()
    second["request"]["messages"] = [{"role": "user", "content": "new"}]
    assert http.post("/api/experiments/chat", json=second).status_code == 200
    assert json.loads(requests[1].content)["messages"] == [
        {"role": "user", "content": "new"}
    ]


@pytest.mark.parametrize(
    "schema",
    [
        {"type": "bogus"},
        {"properties": {"unused": {"$schema": "https://unknown.invalid/schema"}}},
        {"$schema": "http://json-schema.org/draft-07/schema#"},
        {"$ref": "http://localhost/private"},
        {"$dynamicRef": "file:///private"},
        {"$ref": "#/$defs/missing"},
        {"$defs": {"unused": {"$ref": "#missing"}}},
        {
            "examples": [{"$ref": "https://example.invalid/hidden"}],
            "$ref": "#/examples/0",
        },
    ],
)
def test_invalid_schema_is_422_without_http(
    client: ClientState, schema: dict[str, object]
) -> None:
    http, requests, _ = client
    payload = body()
    payload["request"]["format"] = schema
    response = http.post("/api/experiments/chat", json=payload)
    assert response.status_code == 422, response.text
    assert isinstance(response.json()["detail"], list)
    assert requests == []


def test_internal_ref_is_allowed(client: ClientState) -> None:
    http, _, _ = client
    payload = body()
    payload["request"]["format"] = {
        "$defs": {"reply": {"type": "object"}},
        "$ref": "#/$defs/reply",
    }
    assert http.post("/api/experiments/chat", json=payload).status_code == 200


@pytest.mark.parametrize(
    "changes",
    [
        {"done": False},
        {"done_reason": "length"},
        {"eval_count": "2"},
        {"message": {"role": "user", "content": "{}"}},
        {"message": {"role": "assistant", "content": "{broken"}},
        {"message": {"role": "assistant", "content": '{"reply":2}'}},
        {"message": {"role": "assistant", "content": '{"reply":NaN}'}},
        {"message": {"role": "assistant", "content": '{"reply":1e999}'}},
        {"extension": float("inf")},
    ],
)
def test_invalid_output_is_safe_and_correlated(
    client: ClientState, changes: dict[str, object]
) -> None:
    http, _, raw = client
    raw.update(changes)
    result = http.post("/api/experiments/chat", json=body())
    assert result.status_code == 502
    assert result.json()["code"] == "invalid_output"
    assert result.json()["request_id"] == "r1"
    assert "private" not in result.text


def test_chat_openapi_declares_execution(client: ClientState) -> None:
    http, _, _ = client
    responses = http.get("/openapi.json").json()["paths"]["/api/experiments/chat"][
        "post"
    ]["responses"]
    assert "501" not in responses
    assert {"200", "404", "422", "502", "503", "504"} <= responses.keys()


@pytest.mark.parametrize(
    "content,value",
    [
        ("[1,true,null]", [1, True, None]),
        ('"ok"', "ok"),
        ("null", None),
    ],
)
def test_arbitrary_json_values(
    client: ClientState, content: str, value: object
) -> None:
    http, _, raw = client
    raw["message"] = {"role": "assistant", "content": content}
    payload = body()
    payload["request"]["format"] = {}
    result = http.post("/api/experiments/chat", json=payload)
    assert result.status_code == 200, result.text
    assert result.json()["value"] == value


@pytest.mark.parametrize(
    "content", ["NaN", "Infinity", "-Infinity", "1e999", "[NaN]", '{"x":Infinity}']
)
def test_nonfinite_json_is_invalid_even_without_schema_constraints(
    client: ClientState, content: str
) -> None:
    http, _, raw = client
    raw["message"] = {"role": "assistant", "content": content}
    payload = body()
    payload["request"]["format"] = {}
    assert http.post("/api/experiments/chat", json=payload).status_code == 502


@pytest.mark.parametrize(
    "schema",
    [
        {"$defs": {"reply": {"$anchor": "reply", "type": "object"}}, "$ref": "#reply"},
        {
            "$defs": {"reply": {"$dynamicAnchor": "reply", "type": "object"}},
            "$dynamicRef": "#reply",
        },
        {"examples": [{"$ref": "https://example.invalid/annotation"}]},
    ],
)
def test_local_anchors_and_annotation_data(
    client: ClientState, schema: dict[str, object]
) -> None:
    http, _, _ = client
    payload = body()
    payload["request"]["format"] = schema
    result = http.post("/api/experiments/chat", json=payload)
    assert result.status_code == 200, result.text


@pytest.mark.parametrize(
    "status,content,expected,code",
    [
        (404, "{}", 404, "model_missing"),
        (429, "{}", 503, "overloaded"),
        (503, "{}", 503, "overloaded"),
        (400, '{"error":"private"}', 502, "upstream_error"),
        (200, '{"error":"private"}', 502, "upstream_error"),
        (200, "[]", 502, "invalid_output"),
    ],
)
def test_route_failure_is_safe_and_correlated(
    client: ClientState, status: int, content: str, expected: int, code: str
) -> None:
    from server.main import app

    http, _, _ = client
    app.dependency_overrides[get_ollama_gateway] = lambda: OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(
            lambda _: httpx.Response(status, content=content)
        ),
    )
    response = http.post("/api/experiments/chat", json=body())
    assert response.status_code == expected
    assert response.json()["code"] == code
    assert response.json()["request_id"] == "r1"
    assert "private" not in response.text


@pytest.mark.parametrize(
    "schema",
    [
        {
            "$defs": {"reply": {"$id": "urn:local:reply", "type": "object"}},
            "$ref": "urn:local:reply",
        },
        {
            "$id": "https://example.invalid/root",
            "$defs": {"reply": {"$id": "reply", "type": "object"}},
            "$ref": "reply",
        },
    ],
)
def test_embedded_resource_refs_are_local(
    client: ClientState, schema: dict[str, object]
) -> None:
    http, _, _ = client
    payload = body()
    payload["request"]["format"] = schema
    result = http.post("/api/experiments/chat", json=payload)
    assert result.status_code == 200, result.text
