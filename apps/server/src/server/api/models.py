"""Installed model metadata via the configured Ollama host."""

from typing import Annotated

from fastapi import APIRouter, Depends

from ..ollama_gateway import OllamaGateway, get_ollama_gateway
from .contracts import ApiError, ModelDetail, ModelList, ModelShowRequest

router = APIRouter(
    prefix="/models",
    tags=["models"],
    responses={status: {"model": ApiError} for status in (502, 503, 504)},
)
Gateway = Annotated[OllamaGateway, Depends(get_ollama_gateway)]


@router.get("", response_model=ModelList)
async def list_models(gateway: Gateway) -> ModelList:
    return await gateway.list_models()


@router.post("/show", response_model=ModelDetail, responses={404: {"model": ApiError}})
async def show_model(body: ModelShowRequest, gateway: Gateway) -> ModelDetail:
    return await gateway.show_model(body)
