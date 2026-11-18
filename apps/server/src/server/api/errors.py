"""Common placeholder response; never performs external I/O."""

from fastapi.responses import JSONResponse

from ..ollama_gateway import OllamaCallError
from .contracts import ApiError


def not_implemented(request_id: str | None = None) -> JSONResponse:
    error = ApiError(
        code="not_implemented",
        message="This operation is not implemented yet.",
        request_id=request_id,
    )
    return JSONResponse(status_code=501, content=error.model_dump(mode="json"))


def ollama_error_response(error: "OllamaCallError") -> JSONResponse:
    status = {
        "host_resolution": 503,
        "connection": 503,
        "timeout": 504,
        "model_missing": 404,
        "overloaded": 503,
        "authentication": 502,
        "rate_limit": 429,
        "provider_configuration": 503,
    }.get(error.code, 502)
    body = ApiError(
        code=error.code,
        message=error.message,
        request_id=error.request_id,
        retryable=error.retryable,
    )
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))
