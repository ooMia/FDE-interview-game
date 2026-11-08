"""Read-only staged Ollama diagnostics: python -m server.ollama_probe."""

import errno
import json
import sys
from datetime import UTC, datetime
from typing import Any

import httpx
from pydantic import BaseModel, TypeAdapter, ValidationError

from .ollama_host import HostResolutionError, resolve_windows_ollama_url
from .ollama_types import (
    ListResponse,
    ProcessResponse,
    ShowResponse,
    VersionResponse,
)
from .settings import get_settings

_JSON_OBJECT = TypeAdapter(dict[str, object])


def _transport_failure(exc: httpx.TransportError) -> tuple[str, str]:
    if isinstance(exc, httpx.ConnectTimeout):
        return "connect", "connect_timeout"
    if isinstance(exc, httpx.ReadTimeout):
        return "response", "read_timeout"
    if isinstance(exc, httpx.TimeoutException):
        return "transport", "transport_timeout"
    if isinstance(exc, httpx.RemoteProtocolError):
        return "response", "protocol_error"
    cause: BaseException | None = exc
    seen: set[int] = set()
    while cause is not None and id(cause) not in seen:
        seen.add(id(cause))
        if isinstance(cause, OSError):
            if cause.errno in (errno.EPERM, errno.EACCES):
                return "connect", "permission_denied"
            if cause.errno == errno.ECONNREFUSED:
                return "connect", "connection_refused"
        cause = cause.__cause__ or cause.__context__
    if isinstance(exc, httpx.ConnectError):
        return "connect", "connection_error"
    return "transport", "transport_error"


def check_endpoint(
    client: httpx.Client,
    method: str,
    path: str,
    response_type: type[BaseModel],
    *,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Each failed result identifies the earliest observed failing stage."""
    result: dict[str, Any] = {"path": path, "method": method, "http_status": None}
    try:
        response = client.request(method, path, json=body)
    except httpx.TransportError as exc:
        stage, code = _transport_failure(exc)
        return {
            **result,
            "stage": stage,
            "code": code,
            "error_type": type(exc).__name__,
        }
    result["http_status"] = response.status_code
    if response.status_code != 200:
        return {**result, "stage": "http", "code": "http_status"}
    try:
        data = response.json()
    except ValueError:
        return {**result, "stage": "json", "code": "invalid_json"}
    if isinstance(data, dict):
        json_object = _JSON_OBJECT.validate_python(data, strict=True)
        if json_object.get("error") is not None:
            return {**result, "stage": "http", "code": "upstream_error"}
    try:
        parsed = response_type.model_validate(data)
    except ValidationError as exc:
        return {
            **result,
            "stage": "schema",
            "code": "schema_validation",
            "fields": [list(error["loc"]) for error in exc.errors()],
            "response_type": response_type.__name__,
        }
    summary: dict[str, Any] = {}
    if isinstance(parsed, VersionResponse):
        summary["version"] = parsed.version
    if isinstance(parsed, (ListResponse, ProcessResponse)):
        summary["model_count"] = len(parsed.models)
    return {
        **result,
        "stage": "validated",
        "code": "ok",
        "response_type": response_type.__name__,
        **summary,
    }


def main() -> int:
    report: dict[str, Any] = {"observed_at": datetime.now(UTC).isoformat()}
    try:
        settings = get_settings()
        url = resolve_windows_ollama_url()
    except ValidationError as exc:
        report["configuration"] = {
            "stage": "configuration",
            "code": "invalid_settings",
            "fields": [list(e["loc"]) for e in exc.errors()],
        }
        report["http_attempted"] = False
        print(json.dumps(report, ensure_ascii=False))
        return 1
    except HostResolutionError as exc:
        report["resolution"] = {
            "stage": "discovery",
            "code": exc.code,
            "observed_addresses": exc.addresses,
        }
        report["http_attempted"] = False
        print(json.dumps(report, ensure_ascii=False))
        return 1
    report["resolution"] = {"stage": "selected", "code": "ok", "base_url": url}
    report["http_attempted"] = True
    with httpx.Client(
        base_url=url, timeout=settings.ollama_http_timeout_seconds, trust_env=False
    ) as client:
        checks = [
            check_endpoint(client, "GET", "/api/version", VersionResponse),
            check_endpoint(client, "GET", "/api/tags", ListResponse),
            check_endpoint(client, "GET", "/api/ps", ProcessResponse),
            check_endpoint(
                client,
                "POST",
                "/api/show",
                ShowResponse,
                body={"model": settings.ollama_probe_model},
            ),
        ]
    report["checks"] = checks
    report["success"] = all(check["code"] == "ok" for check in checks)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
