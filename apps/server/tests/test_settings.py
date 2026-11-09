from pathlib import Path
from typing import Never

import pytest
from pydantic import ValidationError

from server.settings import Settings

pytestmark = pytest.mark.integration


def test_environment_overrides_dotenv_and_does_not_depend_on_cwd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    example_server_environment: dict[str, str | None],
) -> None:
    local = tmp_path / ".env"
    local.write_text(
        "\n".join(f"{key}={value}" for key, value in example_server_environment.items())
    )
    monkeypatch.setenv("FDE_OLLAMA_HOSTNAME", "another.local")
    monkeypatch.chdir(tmp_path)
    assert Settings(_env_file=local).ollama_hostname == "another.local"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("FDE_OLLAMA_HOSTNAME", ""),
        ("FDE_OLLAMA_HOSTNAME", "https://bad/path"),
        ("FDE_OLLAMA_IPV4_NETWORK", "invalid"),
        ("FDE_OLLAMA_IPV4_NETWORK", "192.168.0.1/24"),
        ("FDE_OLLAMA_PORT", "0"),
        ("FDE_OLLAMA_SCHEME", "ftp"),
        ("FDE_OLLAMA_DISCOVERY_TIMEOUT_SECONDS", "nan"),
        ("FDE_OLLAMA_HTTP_TIMEOUT_SECONDS", "-1"),
        ("FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS", "0"),
        ("FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS", "-1"),
        ("FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS", "nan"),
        ("FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS", "inf"),
        ("FDE_OLLAMA_PROBE_MODEL", ""),
    ],
)
def test_rejects_invalid_environment(
    name: str, value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings()


def test_missing_required_setting_fails_without_hidden_host_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FDE_OLLAMA_HOSTNAME", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_model_request_default_uses_environment_but_explicit_value_wins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pydantic import BaseModel

    from server.ollama_types import ModelConfig, build_chat_request

    class Reply(BaseModel):
        answer: str

    monkeypatch.setenv("FDE_OLLAMA_KEEP_ALIVE", "30s")
    assert ModelConfig(model="test").keep_alive == "30s"
    config = ModelConfig(model="test", keep_alive="1m")
    assert build_chat_request(config, [], "hello", Reply).keep_alive == "1m"


def test_probe_config_error_does_not_attempt_network(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import json

    import server.ollama_probe as probe

    monkeypatch.setenv("FDE_OLLAMA_PORT", "invalid")

    def unexpected() -> Never:
        raise AssertionError("Do not resolve on config failure")

    monkeypatch.setattr(probe, "resolve_windows_ollama_url", unexpected)
    assert probe.main() == 1
    report = json.loads(capsys.readouterr().out)
    assert report["configuration"]["code"] == "invalid_settings"
    assert report["http_attempted"] is False


def test_example_environment_is_valid_without_requiring_specific_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import os

    # Validate the example directly, without environment overrides.
    for key in os.environ:
        if key.startswith("FDE_"):
            monkeypatch.delenv(key)
    Settings(_env_file=Path(__file__).resolve().parents[1] / ".env.example")


def test_default_dotenv_source_is_example(
    example_server_environment: dict[str, str | None],
) -> None:

    assert (
        Settings.model_config.get("env_file")
        == Path(__file__).resolve().parents[1] / ".env.example"
    )
    expected = Settings(_env_file=None)
    assert Settings() == expected


def test_generation_deadline_is_required_and_environment_overrides_example(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS", "45")
    assert Settings().ollama_generation_timeout_seconds == 45
    monkeypatch.delenv("FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_profile_content_directory_is_optional_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FDE_PROFILE_CONTENT_DIR", raising=False)
    assert Settings(_env_file=None).profile_content_dir is None


@pytest.mark.parametrize("value", ["", " ", "\t\n"])
def test_profile_content_directory_rejects_blank_values(
    monkeypatch: pytest.MonkeyPatch,
    value: str,
) -> None:
    monkeypatch.setenv("FDE_PROFILE_CONTENT_DIR", value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_profile_content_directory_environment_overrides_example(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FDE_PROFILE_CONTENT_DIR", "synthetic/content")
    assert Settings().profile_content_dir == "synthetic/content"
