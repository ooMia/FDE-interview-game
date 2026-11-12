"""HTTP execution of the bounded interview runtime."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fde_profile import JobProfile

from ..interview_sessions import InterviewOperationError, InterviewSessions
from ..ollama_gateway import OllamaGateway, get_ollama_gateway
from ..ollama_types import Identifier
from ..settings import get_settings
from .contracts import (
    AnswerSubmit,
    ApiError,
    InterviewCreate,
    InterviewResult,
    InterviewSnapshot,
    InterviewSummary,
    ReflectionSubmit,
    ResumeRequest,
)
from .profiles import get_profiles

router = APIRouter(
    prefix="/interviews",
    tags=["interviews"],
    responses={404: {"model": ApiError}, 409: {"model": ApiError}},
)


async def get_sessions(request: Request) -> InterviewSessions:
    if not hasattr(request.app.state, "interviews"):
        request.app.state.interviews = InterviewSessions(
            db_path=get_settings().interview_db_path
        )
    return request.app.state.interviews


Sessions = Annotated[InterviewSessions, Depends(get_sessions)]
Profiles = Annotated[list[JobProfile], Depends(get_profiles)]
Gateway = Annotated[OllamaGateway, Depends(get_ollama_gateway)]


@router.get("", response_model=list[InterviewSummary])
async def list_interviews(sessions: Sessions) -> list[InterviewSummary]:
    return sessions.list()


@router.post("", response_model=InterviewSnapshot, status_code=202)
async def create_interview(
    body: InterviewCreate, sessions: Sessions, profiles: Profiles, gateway: Gateway
) -> InterviewSnapshot:
    for profile in profiles:
        if profile.profile_id == body.profile_id:
            return sessions.create(profile, body, gateway)
    raise InterviewOperationError("선택한 JD를 찾을 수 없습니다.", missing=True)


@router.get("/{interview_id}", response_model=InterviewSnapshot)
async def get_interview(
    interview_id: Identifier, sessions: Sessions
) -> InterviewSnapshot:
    return sessions.get(interview_id)


@router.post(
    "/{interview_id}/answers", response_model=InterviewSnapshot, status_code=202
)
async def submit_answer(
    interview_id: Identifier, body: AnswerSubmit, sessions: Sessions
) -> InterviewSnapshot:
    return sessions.submit(interview_id, body)


@router.post(
    "/{interview_id}/resume", response_model=InterviewSnapshot, status_code=202
)
async def resume(
    interview_id: Identifier, body: ResumeRequest, sessions: Sessions, gateway: Gateway
) -> InterviewSnapshot:
    return sessions.resume(interview_id, body.request_id, gateway)


@router.post("/{interview_id}/retry", response_model=InterviewSnapshot, status_code=202)
async def retry(interview_id: Identifier, sessions: Sessions) -> InterviewSnapshot:
    return sessions.retry(interview_id)


@router.post("/{interview_id}/interrupt", response_model=InterviewSnapshot)
async def interrupt(interview_id: Identifier, sessions: Sessions) -> InterviewSnapshot:
    return sessions.interrupt(interview_id)


@router.get("/{interview_id}/result", response_model=InterviewResult)
async def result(interview_id: Identifier, sessions: Sessions) -> InterviewResult:
    return sessions.result(interview_id)


@router.post("/{interview_id}/reflections", response_model=InterviewResult)
async def reflections(
    interview_id: Identifier, body: ReflectionSubmit, sessions: Sessions
) -> InterviewResult:
    return sessions.reflect(interview_id, body)


@router.post(
    "/{interview_id}/feedback", response_model=InterviewResult, status_code=202
)
async def final_feedback(
    interview_id: Identifier, sessions: Sessions, gateway: Gateway
) -> InterviewResult:
    return sessions.generate_feedback(interview_id, gateway)


@router.post("/{interview_id}/delete")
async def delete(interview_id: Identifier, sessions: Sessions) -> dict[str, bool]:
    sessions.delete(interview_id)
    return {"deleted": True}


@router.get("/{interview_id}/export")
async def export(interview_id: Identifier, sessions: Sessions) -> dict[str, Any]:
    return sessions.export(interview_id)
