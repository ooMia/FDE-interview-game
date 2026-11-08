"""Declared HTTP contracts; execution is intentionally unimplemented."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..ollama_types import Identifier
from .contracts import (
    AnswerSubmit,
    ApiError,
    InterviewCreate,
    InterviewResult,
    InterviewSnapshot,
)
from .errors import not_implemented

router = APIRouter(
    prefix="/interviews",
    tags=["interviews"],
    responses={501: {"model": ApiError, "description": "Execution not implemented"}},
)


@router.post("", response_model=InterviewSnapshot)
async def interviews_0(body: InterviewCreate) -> JSONResponse:
    return not_implemented()


@router.get("/{interview_id}", response_model=InterviewSnapshot)
async def interviews_1(interview_id: Identifier) -> JSONResponse:
    return not_implemented()


@router.post("/{interview_id}/answers", response_model=InterviewSnapshot)
async def interviews_2(interview_id: Identifier, body: AnswerSubmit) -> JSONResponse:
    return not_implemented(body.submission_id)


@router.post("/{interview_id}/interrupt", response_model=InterviewSnapshot)
async def interviews_3(interview_id: Identifier) -> JSONResponse:
    return not_implemented()


@router.get("/{interview_id}/result", response_model=InterviewResult)
async def interviews_4(interview_id: Identifier) -> JSONResponse:
    return not_implemented()
