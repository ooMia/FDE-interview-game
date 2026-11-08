"""Common placeholder response; never performs external I/O."""

from fastapi.responses import JSONResponse

from .contracts import ApiError


def not_implemented(request_id: str | None = None) -> JSONResponse:
    error = ApiError(
        code="not_implemented",
        message="This operation is not implemented yet.",
        request_id=request_id,
    )
    return JSONResponse(status_code=501, content=error.model_dump(mode="json"))
