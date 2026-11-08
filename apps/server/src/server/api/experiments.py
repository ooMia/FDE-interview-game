"""Declared HTTP contracts; execution is intentionally unimplemented."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .contracts import ApiError, ExperimentRequest, ExperimentResult
from .errors import not_implemented

router = APIRouter(
    prefix="/experiments",
    tags=["experiments"],
    responses={501: {"model": ApiError, "description": "Execution not implemented"}},
)


@router.post("/chat", response_model=ExperimentResult)
async def experiments_0(body: ExperimentRequest) -> JSONResponse:
    return not_implemented(body.request_id)
