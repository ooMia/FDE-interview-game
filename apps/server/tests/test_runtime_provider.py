"""Runtime status is configured state, never a key or an upstream probe."""

import asyncio

import httpx
import pytest
from fastapi import FastAPI

pytestmark = pytest.mark.integration


def test_runtime_is_nonsecret_and_always_ollama_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from server.api.runtime import router

    monkeypatch.delenv("FDE_PROVIDER_ENV_FILE", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-private-key")
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-oss-20b")
    app = FastAPI()
    app.include_router(router, prefix="/api")

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/runtime")
            assert response.status_code == 200
            value = response.json()
            assert value["primary_provider"] == "ollama"
            assert value["fallback_provider"] == "groq"
            assert value["fallback_configured"] is True
            assert value["fallback_model"] == "openai/gpt-oss-20b"
            assert value["max_duration_seconds"] == 900
            assert "synthetic-private-key" not in response.text
            assert "GROQ_API_KEY" not in response.text

    asyncio.run(run())
