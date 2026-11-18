"""Validated deployment settings. Never load the root MCP credentials dotenv."""

from ipaddress import IPv4Network
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, StringConstraints
from pydantic_settings import BaseSettings, SettingsConfigDict

NonEmpty = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
KeepAlive = Annotated[
    str, StringConstraints(pattern=r"^(?:-?\d+|(?:\d+(?:\.\d+)?(?:ns|us|ms|s|m|h))+)$")
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FDE_",
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
        allow_inf_nan=False,
        hide_input_in_errors=True,
    )
    api_title: NonEmpty
    profile_content_dir: NonEmpty | None = None
    profile_catalog_scope: Literal["selected", "all"] = "selected"
    interview_db_path: Path = (
        Path(__file__).resolve().parents[2] / "var" / "interviews.sqlite3"
    )
    ollama_hostname: Annotated[
        str,
        StringConstraints(
            max_length=253,
            pattern=r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+local\.?$",
        ),
    ]
    ollama_ipv4_network: IPv4Network
    ollama_port: int = Field(ge=1, le=65535)
    ollama_scheme: Literal["http", "https"]
    ollama_discovery_timeout_seconds: float = Field(gt=0, le=60)
    ollama_http_timeout_seconds: float = Field(gt=0)
    ollama_generation_timeout_seconds: float = Field(gt=0)
    ollama_probe_model: NonEmpty
    ollama_keep_alive: KeepAlive

    def __init__(self, **values: Any) -> None:
        """Fields may come from environment sources, not constructor arguments."""
        super().__init__(**values)


def get_settings() -> Settings:
    """Read current environment/dotenv; required values have no hidden defaults."""
    return Settings()
