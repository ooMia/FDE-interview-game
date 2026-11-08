"""All server tests load example settings; developer dotenv is never read."""

import os
from pathlib import Path

import pytest
from dotenv import dotenv_values

from server.settings import Settings

EXAMPLE_ENV = Path(__file__).resolve().parents[1] / ".env.example"


@pytest.fixture(autouse=True)
def example_server_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, str | None]:
    for key in list(os.environ):
        if key.startswith("FDE_"):
            monkeypatch.delenv(key)
    # Redirect the settings source itself, not just individual values: a missing
    # example field must never silently fall back to the developer's .env.
    monkeypatch.setitem(Settings.model_config, "env_file", EXAMPLE_ENV)
    values = dotenv_values(EXAMPLE_ENV)
    for key, value in values.items():
        if value is not None:
            monkeypatch.setenv(key, value)
    return values
