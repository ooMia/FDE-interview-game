"""Profile HTTP routes read a synthetic file tree without network access."""

import json
import os
import socket
from collections.abc import Iterator
from pathlib import Path
from typing import Never

import httpx
import pytest
from fastapi.testclient import TestClient
from fde_profile import JobProfile

from server.ollama_gateway import OllamaGateway, get_ollama_gateway
from server.settings import Settings, get_settings

pytestmark = pytest.mark.integration


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, profile_tree: Path) -> Iterator[TestClient]:
    def forbidden(*args: object, **kwargs: object) -> Never:
        raise AssertionError("Network access is forbidden")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setenv("FDE_PROFILE_CONTENT_DIR", str(profile_tree))
    from server.main import app

    with TestClient(app) as value:
        yield value


def test_lists_and_returns_selected_profile(client: TestClient) -> None:
    response = client.get("/api/profiles")
    assert response.status_code == 200
    assert [row["profile_id"] for row in response.json()] == ["sample-b", "sample-a"]
    detail = client.get("/api/profiles/sample-a")
    assert detail.status_code == 200
    assert JobProfile.model_validate_json(detail.text).profile_id == "sample-a"
    assert detail.json()["profile_id"] == "sample-a"
    assert detail.json()["profile_version"] == "1.0.0"
    assert detail.json()["persona"]["fictional"] is True
    assert detail.json()["competencies"][0]["anchors"] == {
        str(n): f"Observed behavior at level {n}" for n in range(5)
    }
    assert detail.json()["source"]["accessed_on"] == "2026-01-01"


@pytest.mark.parametrize("profile_id", ["missing", "reference-only", "excluded-only"])
def test_unknown_reference_and_excluded_profiles_return_404(
    client: TestClient, profile_id: str, profile_tree: Path
) -> None:
    excluded = (profile_tree / "profiles/sample-a.json").read_text()
    (profile_tree / "profiles/excluded-only.json").write_text(
        excluded.replace("sample-a", "excluded-only"), encoding="utf-8"
    )
    response = client.get(f"/api/profiles/{profile_id}")
    assert response.status_code == 404
    assert response.json() == {
        "code": "not_found",
        "message": "Profile was not found.",
        "request_id": None,
        "retryable": False,
    }


def test_unconfigured_catalog_does_not_break_health_or_experiments(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server.main import app

    monkeypatch.delenv("FDE_PROFILE_CONTENT_DIR")
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for path in ("/api/profiles", "/api/profiles/sample-a"):
        response = client.get(path)
        assert response.status_code == 503
        assert response.json() == {
            "code": "profile_unavailable",
            "message": "Profile catalog is unavailable.",
            "request_id": None,
            "retryable": False,
        }
    assert client.get("/api/health").status_code == 200
    app.dependency_overrides[get_ollama_gateway] = lambda: OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                json={
                    "model": "example",
                    "done": True,
                    "done_reason": "stop",
                    "message": {"role": "assistant", "content": '{"reply":"ok"}'},
                },
            )
        ),
    )
    try:
        response = client.post(
            "/api/experiments/chat",
            json={
                "request_id": "synthetic-request",
                "request": {
                    "model": "example",
                    "messages": [{"role": "user", "content": "Synthetic question"}],
                    "format": {"type": "object"},
                },
            },
        )
        assert response.status_code == 200
        assert response.json()["value"] == {"reply": "ok"}
    finally:
        app.dependency_overrides.pop(get_ollama_gateway)


@pytest.mark.parametrize("failure", ["missing", "broken-json", "invalid-profile"])
def test_catalog_failure_is_safe_503(
    client: TestClient, profile_tree: Path, failure: str
) -> None:
    path = profile_tree / "profiles/sample-a.json"
    if failure == "missing":
        path.unlink()
    elif failure == "broken-json":
        path.write_text("{private-synthetic-error", encoding="utf-8")
    else:
        path.write_text('{"private-synthetic-error": true}', encoding="utf-8")
    for route in ("/api/profiles", "/api/profiles/sample-b"):
        response = client.get(route)
        assert response.status_code == 503
        assert response.json() == {
            "code": "profile_unavailable",
            "message": "Profile catalog is unavailable.",
            "request_id": None,
            "retryable": False,
        }
        assert str(profile_tree) not in response.text
        assert "private-synthetic-error" not in response.text
        assert "ValidationError" not in response.text


def test_relative_content_path_is_independent_of_cwd(
    client: TestClient,
    profile_tree: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    server_root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv(
        "FDE_PROFILE_CONTENT_DIR", os.path.relpath(profile_tree, server_root)
    )
    expected = client.get("/api/profiles")
    assert expected.status_code == 200
    elsewhere = tmp_path / "unrelated-cwd"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    response = client.get("/api/profiles")
    assert response.status_code == 200
    assert response.json() == expected.json()
    assert client.get("/api/profiles/sample-a").status_code == 200


def test_summary_preserves_null_facts(client: TestClient) -> None:
    response = client.get("/api/profiles")
    assert response.status_code == 200
    assert response.json()[0] == {
        "profile_id": "sample-b",
        "profile_version": "1.0.0",
        "company": None,
        "title": None,
        "persona_role": "Practice interviewer",
    }


def test_summary_returns_recorded_facts(client: TestClient, profile_tree: Path) -> None:
    path = profile_tree / "profiles/sample-b.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["job"]["company"] = "Synthetic company"
    data["job"]["title"] = "Synthetic FDE"
    path.write_text(json.dumps(data), encoding="utf-8")
    response = client.get("/api/profiles")
    assert response.status_code == 200
    assert response.json()[0]["company"] == "Synthetic company"
    assert response.json()[0]["title"] == "Synthetic FDE"


def test_profile_openapi(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for path, statuses in (
        ("/api/profiles", {"200", "503"}),
        ("/api/profiles/{profile_id}", {"200", "404", "503"}),
    ):
        responses = paths[path]["get"]["responses"]
        assert statuses <= responses.keys()
        assert "501" not in responses
        for status in statuses - {"200"}:
            assert responses[status]["content"]["application/json"]["schema"] == {
                "$ref": "#/components/schemas/ApiError"
            }
    summary = client.get("/openapi.json").json()["components"]["schemas"][
        "ProfileSummary"
    ]
    for field in ("company", "title"):
        assert {"type": "null"} in summary["properties"][field]["anyOf"]
