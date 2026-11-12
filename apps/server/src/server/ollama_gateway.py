"""Small asynchronous Ollama boundary; no retries or retained model state."""

import asyncio
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import cast

import httpx
from jsonschema.exceptions import ValidationError as SchemaValidationError
from pydantic import ValidationError
from referencing.exceptions import Unresolvable

from .experiment_response import (
    parse_experiment_response,
    validate_experiment_schema,
)
from .ollama_host import HostResolutionError, resolve_windows_ollama_url
from .ollama_types import (
    ErrorCode,
    ExperimentRequest,
    ExperimentResult,
    ModelDetail,
    ModelList,
    ModelShowRequest,
)
from .settings import Settings, get_settings


@dataclass(frozen=True)
class ReceivedResponse:
    method: str
    path: str
    status_code: int
    content_type: str | None
    body: bytes


_RESPONSE_OBSERVER: ContextVar[Callable[[ReceivedResponse], None] | None] = ContextVar(
    "ollama_response_observer", default=None
)


@contextmanager
def observe_responses(observer: Callable[[ReceivedResponse], None]) -> Iterator[None]:
    """Opt-in task-local private capture, before status/JSON/schema validation."""
    token = _RESPONSE_OBSERVER.set(observer)
    try:
        yield
    finally:
        _RESPONSE_OBSERVER.reset(token)


class OllamaCallError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        retryable: bool = False,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code: ErrorCode = code
        self.message = message
        self.retryable = retryable
        self.request_id = request_id


def _observe_response(response: httpx.Response, method: str, path: str) -> None:
    observer = _RESPONSE_OBSERVER.get()
    if observer is not None:
        observer(
            ReceivedResponse(
                method=method,
                path=path,
                status_code=response.status_code,
                content_type=response.headers.get("content-type"),
                body=response.content,
            )
        )


def _context_overflow(response: httpx.Response, path: str) -> bool:
    if response.status_code != 400 or path != "/api/chat":
        return False
    try:
        payload = response.json()
        error = payload.get("error", "") if isinstance(payload, dict) else ""
    except ValueError:
        return False
    return (
        isinstance(error, str)
        and "context" in error.lower()
        and any(word in error.lower() for word in ("longer", "exceed"))
    )


def _check_status(response: httpx.Response, path: str) -> None:
    if _context_overflow(response, path):
        raise OllamaCallError(
            "context_limit", "Interview input exceeds model context capacity."
        )
    if response.status_code == 404 and path in ("/api/show", "/api/chat"):
        raise OllamaCallError("model_missing", "Model was not found.")
    if response.status_code in (429, 503):
        raise OllamaCallError(
            "overloaded", "Ollama is unavailable or overloaded.", retryable=True
        )
    if not response.is_success:
        raise OllamaCallError(
            "upstream_error", "Ollama returned an unsuccessful response."
        )


class OllamaGateway:
    def __init__(
        self,
        settings: Settings,
        *,
        resolver: Callable[[], str],
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.resolver = resolver
        self.transport = transport

    async def _request(
        self,
        method: str,
        path: str,
        body: dict[str, object] | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, object]:
        try:
            base_url = await asyncio.to_thread(self.resolver)
        except HostResolutionError as exc:
            raise OllamaCallError(
                "host_resolution", "Ollama host resolution failed.", retryable=True
            ) from exc
        try:
            async with httpx.AsyncClient(
                base_url=base_url,
                timeout=timeout
                if timeout is not None
                else self.settings.ollama_http_timeout_seconds,
                transport=self.transport,
                trust_env=False,
                follow_redirects=False,
            ) as client:
                response = await client.request(method, path, json=body)
        except httpx.TimeoutException as exc:
            raise OllamaCallError(
                "timeout", "Ollama request timed out.", retryable=True
            ) from exc
        except httpx.DecodingError as exc:
            raise OllamaCallError(
                "invalid_output", "Invalid Ollama response encoding."
            ) from exc
        except httpx.TransportError as exc:
            raise OllamaCallError(
                "connection", "Ollama connection failed.", retryable=True
            ) from exc
        _observe_response(response, method, path)
        _check_status(response, path)
        try:
            payload: object = await asyncio.to_thread(response.json)
        except ValueError as exc:
            raise OllamaCallError(
                "invalid_output", "Invalid Ollama JSON response."
            ) from exc
        if not isinstance(payload, dict):
            raise OllamaCallError("invalid_output", "Invalid Ollama response object.")
        if "error" in payload:
            raise OllamaCallError("upstream_error", "Ollama returned an error.")
        # JSON object keys are strings; isinstance above verifies the container.
        return cast(dict[str, object], payload)

    async def list_models(self) -> ModelList:
        payload = await self._request("GET", "/api/tags")
        if not isinstance(payload.get("models"), list):
            raise OllamaCallError("invalid_output", "Invalid Ollama model list.")
        try:
            return ModelList.model_validate(payload)
        except ValidationError as exc:
            raise OllamaCallError(
                "invalid_output", "Invalid Ollama model list."
            ) from exc

    async def show_model(self, body: ModelShowRequest) -> ModelDetail:
        payload = await self._request(
            "POST", "/api/show", body.model_dump(mode="json", exclude_none=True)
        )
        if not isinstance(payload.get("details"), dict):
            raise OllamaCallError("invalid_output", "Invalid Ollama model details.")
        try:
            return ModelDetail.model_validate(payload)
        except ValidationError as exc:
            raise OllamaCallError(
                "invalid_output", "Invalid Ollama model details."
            ) from exc

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        timeout = self.settings.ollama_generation_timeout_seconds
        try:
            async with asyncio.timeout(timeout):
                await asyncio.to_thread(validate_experiment_schema, body.request.format)
                payload = await self._request(
                    "POST",
                    "/api/chat",
                    body.request.model_dump(mode="json", exclude_none=True),
                    timeout=timeout,
                )
                try:
                    return await asyncio.to_thread(
                        parse_experiment_response, payload, body
                    )
                except (
                    ValueError,
                    SchemaValidationError,
                    Unresolvable,
                    RecursionError,
                ) as exc:
                    raise OllamaCallError(
                        "invalid_output", "Invalid Ollama structured response."
                    ) from exc
        except TimeoutError as exc:
            raise OllamaCallError(
                "timeout",
                "Ollama generation timed out.",
                retryable=True,
                request_id=body.request_id,
            ) from exc
        except OllamaCallError as exc:
            exc.request_id = body.request_id
            raise


def get_ollama_gateway() -> OllamaGateway:
    return OllamaGateway(get_settings(), resolver=resolve_windows_ollama_url)
