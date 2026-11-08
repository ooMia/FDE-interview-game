import pytest
from pydantic import JsonValue

pytestmark = pytest.mark.unit
from ollama import ChatResponse, Message
from pydantic import BaseModel, ConfigDict, ValidationError

from server.ollama_types import (
    ConfigureSessionRequest,
    ModelConfig,
    PromptRequest,
    RuntimeOptions,
    SessionView,
    StructuredResult,
    build_chat_request,
    parse_structured_response,
)


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    answer: str


def response(**changes: JsonValue) -> dict[str, JsonValue]:
    return {
        "model": "test:model",
        "done": True,
        "done_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '{"answer":"ok"}',
            "thinking": "separate",
        },
        "eval_count": 5,
        **changes,
    }


def test_builds_sdk_compatible_request_with_schema_and_independent_history() -> None:
    config = ModelConfig(
        model="test:model",
        system_prompt="system",
        think=False,
        options=RuntimeOptions.model_validate(
            {"temperature": 0, "experimental": {"enabled": True}}
        ),
    )
    history = [
        Message(role="user", content="first"),
        Message(role="assistant", content="prior"),
    ]
    request = build_chat_request(config, history, "next", Reply)
    kwargs = request.model_dump(mode="json", exclude_none=True)
    assert kwargs["messages"] == [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "first"},
        {"role": "assistant", "content": "prior"},
        {"role": "user", "content": "next"},
    ]
    assert kwargs["format"] == Reply.model_json_schema()
    assert kwargs["think"] is False and kwargs["stream"] is False
    assert kwargs["options"]["experimental"] == {"enabled": True}
    history[0].content = "changed"
    config.options.temperature = 1
    assert request.messages[1].content == "first"
    assert request.options.temperature == 0


@pytest.mark.parametrize(
    "data",
    [
        {"model": ""},
        {"model": "m", "think": 1},
        {"model": "m", "typo": True},
        {"model": "m", "options": {"num_ctx": 0}},
        {"model": "m", "options": {"num_predict": -1}},
        {"model": "m", "options": {"temperature": float("nan")}},
        {"model": "m", "options": {"experimental": object()}},
    ],
)
def test_rejects_invalid_config(data: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ModelConfig.model_validate(data)


def test_configure_requires_explicit_history_policy_and_prompt_uses_schema_id() -> None:
    with pytest.raises(ValidationError):
        ConfigureSessionRequest.model_validate({"config": ModelConfig(model="m")})
    prompt = PromptRequest(
        request_id="r1",
        text="exact text ",
        response_schema_id="reply.v1",
        timeout_seconds=30,
    )
    assert prompt.text == "exact text "
    assert PromptRequest.model_validate_json(prompt.model_dump_json()) == prompt
    with pytest.raises(ValidationError):
        PromptRequest(
            request_id="r", text="x", response_schema_id="reply.v1", timeout_seconds=0
        )


def test_parses_validated_value_and_keeps_thinking_separate() -> None:
    parsed = parse_structured_response(response(), Reply)
    assert isinstance(parsed.raw, ChatResponse)
    assert parsed.value == Reply(answer="ok")
    assert parsed.raw.message.thinking == "separate"
    assert parsed.raw.eval_count == 5


@pytest.mark.parametrize(
    "changes",
    [
        {"done": False},
        {"done_reason": "length"},
        {"done_reason": "unknown"},
        {"done": "true"},
        {"message": {"role": "user", "content": '{"answer":"x"}'}},
        {"message": {"role": "assistant", "content": '{"answer":1}'}},
        {"message": {"role": "assistant", "content": "not json"}},
        {"message": {"role": "assistant", "content": '{"answer":"x","extra":1}'}},
        {
            "message": {
                "role": "assistant",
                "content": '{"answer":"x"}',
                "tool_calls": [{"function": {"name": "test", "arguments": {}}}],
            }
        },
    ],
)
def test_rejects_incomplete_malformed_or_nonstructured_response(
    changes: dict[str, JsonValue],
) -> None:
    with pytest.raises((ValidationError, ValueError)):
        parse_structured_response(response(**changes), Reply)


def test_result_schema_round_trips_without_leaking_thinking_by_default() -> None:
    parsed = parse_structured_response(response(), Reply)
    view = SessionView(
        session_id="s", revision=1, generation=0, committed_turns=1, busy=False
    )
    result = StructuredResult[Reply](
        request_id="r",
        session=view,
        value=parsed.value,
        model="test:model",
        done_reason="stop",
    )
    assert result.thinking is None
    assert (
        StructuredResult[Reply].model_validate_json(result.model_dump_json()) == result
    )
    assert "value" in StructuredResult[Reply].model_json_schema()["properties"]


def test_sdk_signature_accepts_request_and_default_think_is_omitted() -> None:
    import inspect

    from ollama import AsyncClient

    request = build_chat_request(ModelConfig(model="m"), [], "hi", Reply)
    kwargs = request.model_dump(mode="json", exclude_none=True)
    inspect.signature(AsyncClient.chat).bind(None, **kwargs)
    assert "think" not in kwargs


def test_stream_event_discriminator_and_json_schema() -> None:
    from pydantic import TypeAdapter

    from server.ollama_types import DeltaEvent, StreamEvent

    adapter = TypeAdapter(StreamEvent[Reply])
    event = adapter.validate_python(
        {
            "type": "content_delta",
            "session_id": "s",
            "request_id": "r",
            "generation": 1,
            "revision": 2,
            "delta": '{"answer":',
        }
    )
    assert isinstance(event, DeltaEvent)
    assert adapter.json_schema()["discriminator"]["propertyName"] == "type"
    with pytest.raises(ValidationError):
        adapter.validate_python({"type": "unknown"})


def test_raw_metrics_are_strict_and_extensions_are_json_only() -> None:
    with pytest.raises(ValidationError):
        parse_structured_response(response(eval_count="5"), Reply)
    with pytest.raises(ValidationError):
        RuntimeOptions.model_validate({"experiment": {"nested": float("nan")}})


def test_model_queries_reuse_public_sdk_types() -> None:
    from server.ollama_types import ListResponse, ProcessResponse, ShowResponse

    assert ListResponse.model_validate({"models": []}).models == []
    assert ProcessResponse.model_validate({"models": []}).models == []
    assert ShowResponse.model_validate(
        {"model_info": {}, "capabilities": ["completion"]}
    ).capabilities == ["completion"]
