"""Declared HTTP contracts; execution is intentionally unimplemented."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..ollama_types import Identifier
from .contracts import ApiError, ProfileDetail, ProfileSummary
from .errors import not_implemented

router = APIRouter(
    prefix="/profiles",
    tags=["profiles"],
    responses={501: {"model": ApiError, "description": "Execution not implemented"}},
)


@router.get("", response_model=list[ProfileSummary])
async def profiles_0() -> JSONResponse:
    return not_implemented()


@router.get("/{profile_id}", response_model=ProfileDetail)
async def profiles_1(profile_id: Identifier) -> JSONResponse:
    return not_implemented()
