"""Declared HTTP contracts; execution is intentionally unimplemented."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .contracts import ApiError, ModelDetail, ModelList, ModelShowRequest
from .errors import not_implemented

router = APIRouter(
    prefix="/models",
    tags=["models"],
    responses={501: {"model": ApiError, "description": "Execution not implemented"}},
)


@router.get("", response_model=ModelList)
async def models_0() -> JSONResponse:
    return not_implemented()


@router.post("/show", response_model=ModelDetail)
async def models_1(body: ModelShowRequest) -> JSONResponse:
    return not_implemented()
