"""Ollama-first model execution with one explicit, recorded Groq fallback."""

import asyncio
from time import perf_counter
from typing import Annotated

from fastapi import Depends

from .experiment_response import validate_experiment_schema
from .groq_gateway import GroqGateway
from .interview_loop import InterviewModel
from .ollama_gateway import OllamaCallError, OllamaGateway, get_ollama_gateway
from .ollama_types import (
    ErrorCode,
    ExperimentRequest,
    ExperimentResult,
    ProviderAttempt,
    ProviderExecution,
)
from .provider_settings import ProviderSettings, get_provider_settings

_ELIGIBLE = frozenset(
    {
        "connection",
        "host_resolution",
        "timeout",
        "overloaded",
        "model_missing",
        "upstream_error",
    }
)


class ModelGatewayError(OllamaCallError):
    def __init__(
        self, error: OllamaCallError, execution: ProviderExecution, request_id: str
    ) -> None:
        super().__init__(
            error.code,
            error.message,
            retryable=error.retryable,
            request_id=error.request_id or request_id,
        )
        self.execution = execution


class ModelGateway:
    def __init__(
        self,
        primary: InterviewModel,
        fallback: InterviewModel | None,
        *,
        fallback_model: str,
    ) -> None:
        self.primary = primary
        self.fallback = fallback
        self.fallback_model = fallback_model

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        await asyncio.to_thread(validate_experiment_schema, body.request.format)
        attempts: list[ProviderAttempt] = []
        start = perf_counter()
        try:
            result = await self.primary.chat(body)
        except OllamaCallError as primary_error:
            attempts.append(
                ProviderAttempt(
                    provider="ollama",
                    model=body.request.model,
                    status="failed",
                    error_code=primary_error.code,
                    duration_ms=max(0, (perf_counter() - start) * 1000),
                )
            )
            if primary_error.code not in _ELIGIBLE or self.fallback is None:
                raise ModelGatewayError(
                    primary_error,
                    ProviderExecution(
                        provider="ollama",
                        model=body.request.model,
                        fallback_reason=None,
                        attempts=attempts,
                    ),
                    body.request_id,
                ) from primary_error
            return await self._fallback(body, attempts, primary_error.code)
        attempts.append(
            ProviderAttempt(
                provider="ollama",
                model=body.request.model,
                status="succeeded",
                error_code=None,
                duration_ms=max(0, (perf_counter() - start) * 1000),
            )
        )
        result.execution = ProviderExecution(
            provider="ollama",
            model=body.request.model,
            fallback_reason=None,
            attempts=attempts,
        )
        return result

    async def _fallback(
        self,
        body: ExperimentRequest,
        attempts: list[ProviderAttempt],
        reason: ErrorCode,
    ) -> ExperimentResult:
        assert self.fallback is not None
        start = perf_counter()
        try:
            result = await self.fallback.chat(body)
        except OllamaCallError as fallback_error:
            attempts.append(
                ProviderAttempt(
                    provider="groq",
                    model=self.fallback_model,
                    status="failed",
                    error_code=fallback_error.code,
                    duration_ms=max(0, (perf_counter() - start) * 1000),
                )
            )
            raise ModelGatewayError(
                fallback_error,
                ProviderExecution(
                    provider="groq",
                    model=self.fallback_model,
                    fallback_reason=reason,
                    attempts=attempts,
                ),
                body.request_id,
            ) from fallback_error
        attempts.append(
            ProviderAttempt(
                provider="groq",
                model=self.fallback_model,
                status="succeeded",
                error_code=None,
                duration_ms=max(0, (perf_counter() - start) * 1000),
            )
        )
        result.execution = ProviderExecution(
            provider="groq",
            model=self.fallback_model,
            fallback_reason=reason,
            attempts=attempts,
        )
        return result


def get_model_gateway(
    primary: Annotated[OllamaGateway, Depends(get_ollama_gateway)],
    settings: Annotated[ProviderSettings, Depends(get_provider_settings)],
) -> ModelGateway:
    # Keep local-model metadata separate. Existing Ollama dependency overrides work.
    return ModelGateway(
        primary,
        GroqGateway(settings) if settings.groq_configured else None,
        fallback_model=settings.groq_model,
    )
