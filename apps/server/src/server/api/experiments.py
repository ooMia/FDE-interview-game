"""Stateless structured experiment calls to the configured Ollama host."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.exceptions import RequestValidationError

from ..experiment_response import InvalidExperimentSchema
from ..ollama_gateway import OllamaGateway, get_ollama_gateway
from .contracts import ApiError, ExperimentRequest, ExperimentResult

router = APIRouter(
    prefix="/experiments",
    tags=["experiments"],
    responses={status: {"model": ApiError} for status in (404, 502, 503, 504)},
)
Gateway = Annotated[OllamaGateway, Depends(get_ollama_gateway)]


@router.post("/chat", response_model=ExperimentResult)
async def chat(body: ExperimentRequest, gateway: Gateway) -> ExperimentResult:
    try:
        return await gateway.chat(body)
    except InvalidExperimentSchema as exc:
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("body", "request", "format"),
                    "msg": str(exc),
                }
            ]
        ) from exc
