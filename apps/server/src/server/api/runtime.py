"""Configured provider policy, without keys, local paths or network probing."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends

from ..ollama_types import Contract
from ..provider_settings import ProviderSettings, get_provider_settings
from ..settings import Settings, get_settings

router = APIRouter(tags=["runtime"])


class RuntimeProviderView(Contract):
    primary_provider: Literal["ollama"] = "ollama"
    primary_model: str
    fallback_provider: Literal["groq"] = "groq"
    fallback_model: str
    fallback_configured: bool
    policy: Literal["ollama-first-groq-fallback"] = "ollama-first-groq-fallback"
    max_duration_seconds: Literal[900] = 900


@router.get("/runtime", response_model=RuntimeProviderView)
async def runtime(
    settings: Annotated[Settings, Depends(get_settings)],
    providers: Annotated[ProviderSettings, Depends(get_provider_settings)],
) -> RuntimeProviderView:
    return RuntimeProviderView(
        primary_model=settings.ollama_probe_model,
        fallback_model=providers.groq_model,
        fallback_configured=providers.groq_configured,
    )
