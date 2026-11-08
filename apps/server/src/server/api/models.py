"""Installed model metadata via the configured Ollama host."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from ..ollama_gateway import OllamaCallError, OllamaGateway, get_ollama_gateway
from .contracts import ApiError, ModelDetail, ModelList, ModelShowRequest
from .errors import ollama_error_response

router = APIRouter(
    prefix="/models",
    tags=["models"],
    responses={status: {"model": ApiError} for status in (502, 503, 504)},
)
Gateway = Annotated[OllamaGateway, Depends(get_ollama_gateway)]


@router.get("", response_model=ModelList)
async def list_models(gateway: Gateway) -> ModelList | JSONResponse:
    try:
        return await gateway.list_models()
    except OllamaCallError as exc:
        return ollama_error_response(exc)


@router.post("/show", response_model=ModelDetail, responses={404: {"model": ApiError}})
async def show_model(
    body: ModelShowRequest, gateway: Gateway
) -> ModelDetail | JSONResponse:
    try:
        return await gateway.show_model(body)
    except OllamaCallError as exc:
        return ollama_error_response(exc)
