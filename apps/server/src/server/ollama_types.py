"""Ollama SDK wire types and validated server contracts; no network or session state."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Literal, Self, TypeVar

from ollama import (
    ChatResponse,
    Image,
    ListResponse,
    Message,
    Options,
    ProcessResponse,
    ShowResponse,
)
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    TypeAdapter,
    model_validator,
)

from .settings import get_settings

Identifier = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
Think = bool | Identifier | None
HistoryPolicy = Literal["keep", "reset"]
T = TypeVar("T", bound=BaseModel)

ErrorCode = Literal[
    "host_resolution",
    "connection",
    "timeout",
    "model_missing",
    "unsupported_setting",
    "upstream_error",
    "overloaded",
    "invalid_output",
    "context_limit",
    "busy",
    "cancelled",
    "stale_result",
    "request_conflict",
    "authentication",
    "rate_limit",
    "provider_configuration",
]


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False, validate_assignment=True
    )


ModelList = ListResponse


class ModelDetail(ShowResponse):
    """SDK fields plus provider extension metadata, without inferred support."""

    model_config = ConfigDict(extra="allow")


class RuntimeOptions(Options):
    """SDK options plus JSON-only experimental options; bounded MVP generation."""

    model_config = ConfigDict(
        extra="allow", strict=True, allow_inf_nan=False, validate_assignment=True
    )
    temperature: float | None = Field(default=None, ge=0)
    num_ctx: int | None = Field(default=None, gt=0)
    num_predict: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_extensions(self) -> Self:
        TypeAdapter(
            dict[str, JsonValue], config=ConfigDict(allow_inf_nan=False)
        ).validate_python(self.__pydantic_extra__ or {}, strict=True)
        return self


class ModelConfig(Contract):
    model: Identifier
    system_prompt: str = ""
    options: RuntimeOptions = Field(default_factory=RuntimeOptions)
    think: Think = None
    expose_thinking: bool = False
    keep_alive: Identifier | int = Field(
        default_factory=lambda: get_settings().ollama_keep_alive
    )


class CreateSessionRequest(Contract):
    config: ModelConfig


class ConfigureSessionRequest(CreateSessionRequest):
    history_policy: HistoryPolicy


class SessionRequest(Contract):
    session_id: Identifier


class ResetContextRequest(SessionRequest):
    """Clear conversation history while retaining config; not model unload."""


class CloseSessionRequest(SessionRequest):
    pass


class CancelRequest(Contract):
    request_id: Identifier


class PromptRequest(Contract):
    """Session ID belongs in the route; schema ID resolves in a server registry."""

    request_id: Identifier
    text: Annotated[str, StringConstraints(min_length=1)]
    response_schema_id: Identifier
    timeout_seconds: float = Field(gt=0)


class SessionView(Contract):
    session_id: Identifier
    revision: int = Field(ge=0)
    generation: int = Field(ge=0)
    committed_turns: int = Field(ge=0)
    busy: bool


class ChatMessage(BaseModel):
    """Text chat subset; preserve SDK thinking field separately from content."""

    model_config = ConfigDict(extra="forbid", strict=True)
    role: Literal["system", "user", "assistant"]
    content: str
    thinking: str | None = None
    images: Sequence[Image] | None = None
    tool_calls: Sequence[Message.ToolCall] | None = None
    tool_name: str | None = None

    @model_validator(mode="after")
    def text_only(self) -> Self:
        if self.images or self.tool_calls or self.tool_name:
            raise ValueError("Only text messages are supported by this contract")
        return self


class ChatRequest(Contract):
    """Public SDK chat kwargs. Serialize with mode=json, exclude_none=True."""

    model: Identifier
    messages: list[ChatMessage]
    options: RuntimeOptions = Field(default_factory=RuntimeOptions)
    format: dict[str, JsonValue]
    think: Think = None
    stream: Literal[False] = False
    truncate: bool | None = None
    shift: bool | None = None
    keep_alive: Identifier | int = Field(
        default_factory=lambda: get_settings().ollama_keep_alive
    )


class ModelRequest(Contract):
    model: Identifier


ModelShowRequest = ModelRequest


class VersionResponse(Contract):
    version: Identifier


class GenerationMetrics(Contract):
    total_duration: int | None = Field(default=None, ge=0)
    load_duration: int | None = Field(default=None, ge=0)
    prompt_eval_count: int | None = Field(default=None, ge=0)
    prompt_eval_cached_count: int | None = Field(default=None, ge=0)
    prompt_eval_duration: int | None = Field(default=None, ge=0)
    eval_count: int | None = Field(default=None, ge=0)
    eval_duration: int | None = Field(default=None, ge=0)


class ExperimentRequest(Contract):
    request_id: Identifier
    request: ChatRequest
    expose_thinking: bool = False


class ProviderAttempt(Contract):
    provider: Literal["ollama", "groq"]
    model: Identifier
    status: Literal["succeeded", "failed"]
    error_code: ErrorCode | None
    duration_ms: float = Field(ge=0)


class ProviderExecution(Contract):
    provider: Literal["ollama", "groq"]
    model: Identifier
    fallback_reason: ErrorCode | None
    attempts: list[ProviderAttempt] = Field(min_length=1)


class ExperimentResult(Contract):
    request_id: Identifier
    value: JsonValue
    content: str
    thinking: str | None = None
    raw_response: dict[str, JsonValue]
    execution: ProviderExecution | None = None
    metrics: GenerationMetrics = Field(default_factory=GenerationMetrics)


class StructuredResult[T: BaseModel](Contract):
    request_id: Identifier
    session: SessionView
    value: T
    model: Identifier
    done_reason: Literal["stop"]
    thinking: str | None = None
    metrics: GenerationMetrics = Field(default_factory=GenerationMetrics)


class ParsedResponse[T: BaseModel](Contract):
    """Internal validated result; raw contains thinking, so not a UI response."""

    value: T
    raw: ChatResponse


class ErrorResponse(Contract):
    code: ErrorCode
    message: str
    request_id: Identifier | None = None
    retryable: bool = False


class DeltaEvent(Contract):
    type: Literal["thinking_delta", "content_delta"]
    session_id: Identifier
    request_id: Identifier
    generation: int = Field(ge=0)
    revision: int = Field(ge=0)
    delta: str


class CompletedEvent[T: BaseModel](Contract):
    type: Literal["completed"] = "completed"
    result: StructuredResult[T]


class FailedEvent(Contract):
    type: Literal["failed"] = "failed"
    session_id: Identifier
    request_id: Identifier
    generation: int = Field(ge=0)
    revision: int = Field(ge=0)
    error: ErrorResponse


type StreamEvent[T: BaseModel] = Annotated[
    DeltaEvent | CompletedEvent[T] | FailedEvent, Field(discriminator="type")
]


def build_chat_request[T: BaseModel](
    config: ModelConfig,
    history: Sequence[Message],
    text: str,
    response_type: type[T],
) -> ChatRequest:
    """Snapshot settings/history and use the caller's Pydantic JSON schema."""
    messages = [ChatMessage(role="system", content=config.system_prompt)]
    for message in history:
        if message.role not in ("user", "assistant"):
            raise ValueError("History must contain only user/assistant messages")
        messages.append(
            ChatMessage.model_validate(message.model_dump(exclude_none=True))
        )
    messages.append(ChatMessage(role="user", content=text))
    return ChatRequest(
        model=config.model,
        messages=messages,
        options=config.options.model_copy(deep=True),
        format=response_type.model_json_schema(),
        think=config.think,
        keep_alive=config.keep_alive,
    )


def parse_structured_response[T: BaseModel](
    response: Mapping[str, JsonValue] | ChatResponse,
    response_type: type[T],
) -> ParsedResponse[T]:
    """Validate a complete text answer before any conversation state is updated.

    Raises ValueError/ValidationError. SDK objects may already have coerced values;
    pass the original HTTP JSON mapping when strict wire validation is required.
    """
    data = (
        response.model_dump() if isinstance(response, ChatResponse) else dict(response)
    )
    if data.get("error") is not None:
        raise ValueError("Ollama returned an error")
    if data.get("done") is not True or data.get("done_reason") != "stop":
        raise ValueError("Expected a completed generation with done_reason=stop")
    model = data.get("model")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Missing response model")
    message = ChatMessage.model_validate(data.get("message"))
    if message.role != "assistant":
        raise ValueError("Expected an assistant message")
    raw = ChatResponse.model_validate(data)
    GenerationMetrics.model_validate(
        {key: data[key] for key in GenerationMetrics.model_fields if key in data}
    )
    value = response_type.model_validate_json(message.content, strict=True)
    return ParsedResponse[response_type](value=value, raw=raw)


# These are public SDK types, not local copies. Keep vendor response extensions.
__all__ = [
    "CancelRequest",
    "ChatMessage",
    "ChatRequest",
    "ChatResponse",
    "CloseSessionRequest",
    "CompletedEvent",
    "ConfigureSessionRequest",
    "CreateSessionRequest",
    "DeltaEvent",
    "ErrorResponse",
    "ExperimentRequest",
    "ExperimentResult",
    "FailedEvent",
    "GenerationMetrics",
    "ListResponse",
    "Message",
    "ModelConfig",
    "ModelDetail",
    "ModelList",
    "ModelRequest",
    "ModelShowRequest",
    "Options",
    "ParsedResponse",
    "ProcessResponse",
    "ProviderAttempt",
    "ProviderExecution",
    "PromptRequest",
    "ResetContextRequest",
    "RuntimeOptions",
    "SessionRequest",
    "SessionView",
    "ShowResponse",
    "StreamEvent",
    "StructuredResult",
    "VersionResponse",
    "build_chat_request",
    "parse_structured_response",
]
