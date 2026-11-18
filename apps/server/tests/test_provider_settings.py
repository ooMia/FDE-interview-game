"""Explicit server-only provider configuration; developer keys are never read."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from server.ollama_gateway import OllamaCallError

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def provider_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "FDE_PROVIDER_ENV_FILE",
        "GROQ_API_KEY",
        "LLM_MODEL",
        "LLM_PROVIDER",
        "FDE_GROQ_MODEL",
        "FDE_GROQ_TIMEOUT_SECONDS",
        "FDE_GROQ_MAX_COMPLETION_TOKENS",
        "FDE_GROQ_MAX_INPUT_CHARACTERS",
    ):
        monkeypatch.delenv(key, raising=False)


def test_only_explicit_provider_dotenv_is_loaded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server.provider_settings import get_provider_settings

    (tmp_path / ".env").write_text("GROQ_API_KEY=not-a-real-key\n")
    monkeypatch.chdir(tmp_path)
    assert not get_provider_settings().groq_configured
    selected = tmp_path / "selected.env"
    selected.write_text(
        "GROQ_API_KEY=synthetic-provider-key\n"
        "LLM_PROVIDER=groq\nLLM_MODEL=openai/gpt-oss-20b\n"
    )
    monkeypatch.setenv("FDE_PROVIDER_ENV_FILE", str(selected))
    settings = get_provider_settings()
    assert settings.groq_configured
    assert settings.groq_model == "openai/gpt-oss-20b"
    assert "synthetic-provider-key" not in repr(settings)
    assert "groq_api_key" not in settings.model_dump(mode="json")


def test_environment_override_and_bounded_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server.provider_settings import get_provider_settings

    selected = tmp_path / "selected.env"
    selected.write_text("GROQ_API_KEY=synthetic-key\nLLM_MODEL=file-model\n")
    monkeypatch.setenv("FDE_PROVIDER_ENV_FILE", str(selected))
    monkeypatch.setenv("FDE_GROQ_MODEL", "environment-model")
    assert get_provider_settings().groq_model == "environment-model"
    monkeypatch.setenv("FDE_GROQ_MAX_COMPLETION_TOKENS", "0")
    with pytest.raises(OllamaCallError) as caught:
        get_provider_settings()
    assert caught.value.code == "provider_configuration"


def test_blank_secret_is_unconfigured_and_invalid_values_hide_input() -> None:
    from server.provider_settings import ProviderSettings

    assert not ProviderSettings(GROQ_API_KEY="   ").groq_configured
    with pytest.raises(ValidationError) as caught:
        ProviderSettings(FDE_GROQ_TIMEOUT_SECONDS="synthetic-private-value")
    assert "synthetic-private-value" not in str(caught.value)
