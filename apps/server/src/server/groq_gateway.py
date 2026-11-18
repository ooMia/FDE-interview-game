"""One bounded Groq HTTP call, adapted to the existing structured-model contract."""

import asyncio
from copy import deepcopy
from typing import Any, cast

import httpx
from jsonschema.exceptions import ValidationError as SchemaValidationError
from pydantic import JsonValue, ValidationError
from referencing.exceptions import Unresolvable

from .experiment_response import parse_experiment_response, validate_experiment_schema
from .ollama_gateway import OllamaCallError
from .ollama_types import ErrorCode, ExperimentRequest, ExperimentResult
from .provider_settings import ProviderSettings

_BASE_URL = "https://api.groq.com/openai/v1"


def strict_schema(schema: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """Require all object fields without weakening local schema validation."""
    result = deepcopy(schema)

    def visit(node: Any) -> None:
        if not isinstance(node, dict):
            return
        properties = node.get("properties")
        if node.get("type") == "object" or isinstance(properties, dict):
            properties = properties or {}
            node["properties"] = properties
            node["required"] = list(properties)
            node["additionalProperties"] = False
        if isinstance(properties, dict):
            for value in properties.values():
                visit(value)
        definitions = node.get("$defs", {})
        if isinstance(definitions, dict):
            for value in definitions.values():
                visit(value)
        for keyword in ("anyOf", "allOf", "oneOf", "prefixItems"):
            for value in node.get(keyword, []):
                visit(value)
        visit(node.get("items"))

    visit(result)
    return result


def _without_reasoning(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _without_reasoning(item)
            for key, item in value.items()
            if key not in {"reasoning", "reasoning_content", "thinking"}
        }
    if isinstance(value, list):
        return [_without_reasoning(item) for item in value]
    return value


def _check_status(response: httpx.Response) -> None:
    if response.is_success:
        return
    codes: dict[int, ErrorCode] = {
        401: "authentication",
        403: "authentication",
        404: "model_missing",
        429: "rate_limit",
        503: "overloaded",
    }
    code = codes.get(response.status_code, "upstream_error")
    raise OllamaCallError(
        code,
        {
            "authentication": "Groq 인증 설정을 확인해 주세요.",
            "rate_limit": (
                "Groq 사용 한도에 도달했습니다. 잠시 후 직접 다시 시도해 주세요."
            ),
            "model_missing": "설정한 Groq 모델을 사용할 수 없습니다.",
        }.get(code, "Groq 응답을 받지 못했습니다."),
        # No automatic retry, including HTTP 429.
        retryable=False,
    )


class GroqGateway:
    def __init__(
        self,
        settings: ProviderSettings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.transport = transport

    def _body(self, body: ExperimentRequest) -> dict[str, object]:
        messages = [
            {"role": message.role, "content": message.content}
            for message in body.request.messages
        ]
        if sum(len(message["content"]) for message in messages) > (
            self.settings.groq_max_input_characters
        ):
            raise OllamaCallError(
                "context_limit",
                "Groq 입력 크기 제한을 넘었습니다. 원문은 줄이지 않았습니다.",
            )
        wire: dict[str, object] = {
            "model": self.settings.groq_model,
            "messages": messages,
            "stream": False,
            "max_completion_tokens": min(
                body.request.options.num_predict
                or self.settings.groq_max_completion_tokens,
                self.settings.groq_max_completion_tokens,
            ),
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "fde_interview",
                    "strict": True,
                    "schema": strict_schema(body.request.format),
                },
            },
        }
        if body.request.options.temperature is not None:
            wire["temperature"] = body.request.options.temperature
        if self.settings.groq_model.startswith("openai/gpt-oss-"):
            wire["reasoning_effort"] = "low"
            wire["include_reasoning"] = body.expose_thinking
        return wire

    def _parse(self, payload: Any, body: ExperimentRequest) -> ExperimentResult:
        if not isinstance(payload, dict):
            raise ValueError("Expected a completion object")
        choices = payload.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ValueError("Expected exactly one completion")
        choice = choices[0]
        message = choice.get("message") if isinstance(choice, dict) else None
        if not isinstance(message, dict) or message.get("role") != "assistant":
            raise ValueError("Expected an assistant completion")
        normalized_message = {
            "role": "assistant",
            "content": message.get("content"),
        }
        if body.expose_thinking and isinstance(message.get("reasoning"), str):
            normalized_message["thinking"] = message["reasoning"]
        normalized = {
            "model": payload.get("model"),
            "done": True,
            "done_reason": choice.get("finish_reason"),
            "message": normalized_message,
        }
        result = parse_experiment_response(normalized, body)
        result.raw_response["provider"] = "groq"
        original = payload if body.expose_thinking else _without_reasoning(payload)
        result.raw_response["provider_response"] = cast(JsonValue, original)
        return result

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        if not self.settings.groq_configured:
            raise OllamaCallError(
                "provider_configuration",
                "Groq fallback이 설정되지 않았습니다.",
                request_id=body.request_id,
            )
        assert self.settings.groq_api_key is not None
        try:
            async with asyncio.timeout(self.settings.groq_timeout_seconds):
                await asyncio.to_thread(validate_experiment_schema, body.request.format)
                wire = self._body(body)
                async with httpx.AsyncClient(
                    base_url=_BASE_URL + "/",
                    timeout=self.settings.groq_timeout_seconds,
                    transport=self.transport,
                    trust_env=False,
                    follow_redirects=False,
                ) as client:
                    response = await client.post(
                        "chat/completions",
                        json=wire,
                        headers={
                            "Authorization": "Bearer "
                            + self.settings.groq_api_key.get_secret_value(),
                        },
                    )
                _check_status(response)
                payload = await asyncio.to_thread(response.json)
                return await asyncio.to_thread(self._parse, payload, body)
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise OllamaCallError(
                "timeout",
                "Groq 응답 대기 시간이 지났습니다.",
                request_id=body.request_id,
            ) from exc
        except httpx.TransportError as exc:
            raise OllamaCallError(
                "connection",
                "Groq에 연결하지 못했습니다.",
                request_id=body.request_id,
            ) from exc
        except (
            ValueError,
            ValidationError,
            SchemaValidationError,
            Unresolvable,
            RecursionError,
        ) as exc:
            raise OllamaCallError(
                "invalid_output",
                "Groq 응답 형식이나 근거를 확인하지 못했습니다.",
                request_id=body.request_id,
            ) from exc
        except OllamaCallError as exc:
            exc.request_id = body.request_id
            raise
