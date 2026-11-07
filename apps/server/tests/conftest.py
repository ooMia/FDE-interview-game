"""Use the committed example settings, never developer-specific dotenv values."""
from pathlib import Path

import pytest
from dotenv import dotenv_values


@pytest.fixture(autouse=True)
def example_server_environment(monkeypatch):
    for key, value in dotenv_values(Path(__file__).resolve().parents[1] / '.env.example').items():
        if value is not None:
            monkeypatch.setenv(key, value)
