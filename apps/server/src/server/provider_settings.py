"""Server-only optional fallback settings from an explicitly selected dotenv."""

import os
from pathlib import Path
from typing import Annotated, Any

from pydantic import AliasChoices, Field, SecretStr, StringConstraints, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from .ollama_gateway import OllamaCallError

NonEmpty = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]


class ProviderSettings(BaseSettings):
    # Never discover a cwd/root dotenv: it can contain unrelated MCP credentials.
    model_config = SettingsConfigDict(
        env_file=None, extra="ignore", hide_input_in_errors=True, allow_inf_nan=False
    )
    groq_api_key: SecretStr | None = Field(
        default=None, validation_alias="GROQ_API_KEY", exclude=True
    )
    groq_model: NonEmpty = Field(
        default="openai/gpt-oss-20b",
        validation_alias=AliasChoices("FDE_GROQ_MODEL", "LLM_MODEL"),
    )
    legacy_provider: str | None = Field(default=None, validation_alias="LLM_PROVIDER")
    groq_timeout_seconds: float = Field(
        default=30, gt=0, le=120, validation_alias="FDE_GROQ_TIMEOUT_SECONDS"
    )
    groq_max_completion_tokens: int = Field(
        default=2048,
        ge=64,
        le=8192,
        validation_alias="FDE_GROQ_MAX_COMPLETION_TOKENS",
    )
    groq_max_input_characters: int = Field(
        default=120000,
        gt=0,
        le=500000,
        validation_alias="FDE_GROQ_MAX_INPUT_CHARACTERS",
    )

    def __init__(self, **values: Any) -> None:
        super().__init__(**values)

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key.get_secret_value().strip())


def get_provider_settings() -> ProviderSettings:
    """Read only FDE_PROVIDER_ENV_FILE when selected; environment wins over it."""
    selected = os.environ.get("FDE_PROVIDER_ENV_FILE")
    path = Path(selected).expanduser().resolve() if selected else None
    if path is not None and not path.is_file():
        raise OllamaCallError(
            "provider_configuration", "모델 제공자 설정 파일을 확인해 주세요."
        )
    try:
        return ProviderSettings(_env_file=path)
    except ValidationError as exc:
        raise OllamaCallError(
            "provider_configuration", "모델 제공자 설정 값을 확인해 주세요."
        ) from exc
