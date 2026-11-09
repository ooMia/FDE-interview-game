"""Real app/SDK/module wiring; synthetic payloads and no external network."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from ollama import ChatResponse, Client
from pydantic import BaseModel, ConfigDict

from server.ollama_types import (
    ChatRequest,
    ModelConfig,
    RuntimeOptions,
    build_chat_request,
    parse_structured_response,
)
from server.settings import get_settings

pytestmark = pytest.mark.integration


def test_fastapi_health_and_openapi_use_validated_settings() -> None:
    from server.main import app

    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        schema = client.get("/openapi.json").json()
        assert schema["info"]["title"] == get_settings().api_title
        assert "/api/health" in schema["paths"]


def test_request_sdk_and_structured_parser_interoperate() -> None:
    class Reply(BaseModel):
        model_config = ConfigDict(extra="forbid", strict=True)
        answer: str

    settings = get_settings()
    config = ModelConfig(
        model=settings.ollama_probe_model,
        system_prompt="Return the requested JSON.",
        options=RuntimeOptions(temperature=0),
        think=False,
    )
    payload = build_chat_request(config, [], "Hello", Reply)
    requests: list[dict[str, object]] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "model": config.model,
                "done": True,
                "done_reason": "stop",
                "message": {"role": "assistant", "content": '{"answer":"Hello"}'},
                "eval_count": 4,
            },
        )

    # SDK encoding/decoding remains real; replace only remote HTTP I/O.
    sdk = Client(host="http://synthetic.test", transport=httpx.MockTransport(respond))
    raw: ChatResponse = sdk.chat(**payload.model_dump(mode="json", exclude_none=True))
    parsed = parse_structured_response(raw, Reply)
    assert parsed.value.answer == "Hello"
    assert parsed.raw.eval_count == 4

    captured_request = requests[0]
    app_request = captured_request.copy()
    assert app_request.pop("tools", None) == []

    wire_request = ChatRequest.model_validate(app_request)
    assert wire_request.format == Reply.model_json_schema()
    assert wire_request.messages[0].content == config.system_prompt
    assert captured_request.get("keep_alive") == settings.ollama_keep_alive
