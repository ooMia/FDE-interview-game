"""Route wiring checks with synthetic requests and no network access."""

import socket
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Network access is forbidden")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    from server.main import app

    with TestClient(app) as value:
        yield value


CASES: list[tuple[str, str, dict[str, object] | None]] = [
    ("GET", "/api/profiles", None),
    ("GET", "/api/profiles/example", None),
    (
        "POST",
        "/api/interviews",
        {"profile_id": "example", "config": {"model": "example"}},
    ),
    ("GET", "/api/interviews/i1", None),
    (
        "POST",
        "/api/interviews/i1/answers",
        {
            "submission_id": "s1",
            "question_id": "q1",
            "text": "합성 답변",
            "input_mode": "manual",
        },
    ),
    ("POST", "/api/interviews/i1/interrupt", None),
    ("GET", "/api/interviews/i1/result", None),
    ("GET", "/api/models", None),
    ("POST", "/api/models/show", {"model": "example"}),
    (
        "POST",
        "/api/experiments/chat",
        {
            "request_id": "r1",
            "request": {"model": "example", "messages": [], "format": {}},
        },
    ),
]


@pytest.mark.parametrize("method,path,body", CASES)
def test_routes_are_explicit_placeholders(
    client: TestClient, method: str, path: str, body: dict[str, object] | None
) -> None:
    response = client.request(method, path, json=body)
    assert response.status_code == 501
    assert response.json() == {
        "code": "not_implemented",
        "message": "This operation is not implemented yet.",
        "request_id": (body or {}).get("request_id", (body or {}).get("submission_id")),
        "retryable": False,
    }


def test_openapi_declares_success_and_placeholder(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for method, path, _ in CASES:
        template = path.replace("/profiles/example", "/profiles/{profile_id}").replace(
            "/interviews/i1", "/interviews/{interview_id}"
        )
        operation = paths[template][method.lower()]
        assert "schema" in operation["responses"]["200"]["content"]["application/json"]
        assert operation["responses"]["501"]["content"]["application/json"]["schema"][
            "$ref"
        ].endswith("/ApiError")
    assert client.get("/api/health").json() == {"status": "ok"}


@pytest.mark.parametrize(
    "path,body",
    [
        ("/api/interviews", {}),
        (
            "/api/interviews/i1/answers",
            {
                "submission_id": "s1",
                "question_id": "q1",
                "text": " ",
                "input_mode": "manual",
            },
        ),
        (
            "/api/interviews/i1/answers",
            {
                "submission_id": "s1",
                "question_id": "q1",
                "text": "답변",
                "input_mode": "audio",
            },
        ),
        (
            "/api/experiments/chat",
            {
                "request_id": "r1",
                "request": {
                    "model": "example",
                    "messages": [],
                    "format": {},
                    "stream": True,
                },
            },
        ),
    ],
)
def test_invalid_requests_fail_before_placeholder(
    client: TestClient, path: str, body: dict[str, object]
) -> None:
    assert client.post(path, json=body).status_code == 422
