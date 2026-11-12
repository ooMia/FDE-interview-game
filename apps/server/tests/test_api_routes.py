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
]


@pytest.mark.parametrize("method,path,body", CASES)
def test_unknown_interviews_return_typed_not_found(
    client: TestClient, method: str, path: str, body: dict[str, object] | None
) -> None:
    response = client.request(method, path, json=body)
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
    assert response.json()["retryable"] is False


def test_openapi_declares_execution_and_typed_errors(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for method, path, _ in CASES:
        template = path.replace("/interviews/i1", "/interviews/{interview_id}")
        operation = paths[template][method.lower()]
        success = (
            "202" if method == "POST" and not path.endswith("interrupt") else "200"
        )
        assert (
            "schema" in operation["responses"][success]["content"]["application/json"]
        )
        assert "501" not in operation["responses"]
        assert operation["responses"]["404"]["content"]["application/json"]["schema"][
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
