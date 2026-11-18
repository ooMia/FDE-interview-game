"""Selected JD profiles from the configured local content catalog."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from fde_profile import JobProfile

from ..ollama_types import Identifier
from ..profile_catalog import ProfileCatalogError, load_profiles
from ..settings import get_settings
from .contracts import ApiError, ProfileDetail, ProfileSummary

router = APIRouter(
    prefix="/profiles",
    tags=["profiles"],
    responses={503: {"model": ApiError, "description": "Profile catalog unavailable"}},
)


def get_profiles() -> list[JobProfile]:
    settings = get_settings()
    content_dir = settings.profile_content_dir
    if content_dir is None:
        raise ProfileCatalogError("Profile content directory is not configured")
    return load_profiles(
        Path(__file__).resolve().parents[3] / content_dir,
        include_references=settings.profile_catalog_scope == "all",
    )


@router.get("", response_model=list[ProfileSummary])
def list_profiles(
    profiles: Annotated[list[JobProfile], Depends(get_profiles)],
) -> list[ProfileSummary]:
    return [
        ProfileSummary(
            profile_id=profile.profile_id,
            profile_version=profile.profile_version,
            company=profile.job.company,
            title=profile.job.title,
            persona_role=profile.persona.role,
        )
        for profile in profiles
    ]


@router.get(
    "/{profile_id}", response_model=ProfileDetail, responses={404: {"model": ApiError}}
)
def get_profile(
    profile_id: Identifier,
    profiles: Annotated[list[JobProfile], Depends(get_profiles)],
) -> JSONResponse:
    for profile in profiles:
        if profile.profile_id == profile_id:
            # The loader validated this instance. Dump aliases explicitly: nested
            # score anchors use numeric JSON keys and cannot revalidate by name.
            return JSONResponse(content=profile.model_dump(mode="json"))
    error = ApiError(code="not_found", message="Profile was not found.")
    return JSONResponse(status_code=404, content=error.model_dump(mode="json"))
