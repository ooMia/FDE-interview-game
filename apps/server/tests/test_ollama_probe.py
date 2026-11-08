import errno

import httpx
import pytest

pytestmark = pytest.mark.unit
from server.ollama_probe import check_endpoint
from server.ollama_types import VersionResponse


@pytest.mark.parametrize(
    ("status", "body", "stage", "code"),
    [
        (200, b'{"version":"0.34.3"}', "validated", "ok"),
        (404, b'{"error":"missing"}', "http", "http_status"),
        (200, b"not json", "json", "invalid_json"),
        (200, b'{"version":42}', "schema", "schema_validation"),
    ],
)
def test_separates_http_json_and_schema(status, body, stage, code):
    transport = httpx.MockTransport(
        lambda request: httpx.Response(status, content=body)
    )
    with httpx.Client(base_url="http://test", transport=transport) as client:
        result = check_endpoint(client, "GET", "/api/version", VersionResponse)
    assert (result["stage"], result["code"]) == (stage, code)
    assert result["http_status"] == status


@pytest.mark.parametrize(
    ("error", "stage", "code"),
    [
        (httpx.ConnectTimeout("timeout"), "connect", "connect_timeout"),
        (httpx.ReadTimeout("timeout"), "response", "read_timeout"),
        (httpx.RemoteProtocolError("bad HTTP"), "response", "protocol_error"),
    ],
)
def test_transport_failures_do_not_claim_schema_failure(error, stage, code):
    def fail(request):
        raise error

    with httpx.Client(
        base_url="http://test", transport=httpx.MockTransport(fail)
    ) as client:
        result = check_endpoint(client, "GET", "/api/version", VersionResponse)
    assert (result["stage"], result["code"]) == (stage, code)
    assert result["http_status"] is None


@pytest.mark.parametrize(
    ("number", "code"),
    [(errno.EPERM, "permission_denied"), (errno.ECONNREFUSED, "connection_refused")],
)
def test_local_permission_denial_is_not_server_connection_refusal(number, code):
    def fail(request):
        raise httpx.ConnectError("connect failed") from OSError(number, "probe")

    with httpx.Client(
        base_url="http://test", transport=httpx.MockTransport(fail)
    ) as client:
        result = check_endpoint(client, "GET", "/api/version", VersionResponse)
    assert result["code"] == code


def test_discovery_failure_reports_no_http_attempt(monkeypatch, capsys):
    import json

    import server.ollama_probe as probe
    from server.ollama_host import HostResolutionError

    def fail():
        raise HostResolutionError("no_lan_address", "no LAN reply", ("218.38.137.27",))

    monkeypatch.setattr(probe, "resolve_windows_ollama_url", fail)

    def unexpected_client(*args, **kwargs):
        raise AssertionError("HTTP must not be attempted")

    monkeypatch.setattr(probe.httpx, "Client", unexpected_client)
    assert probe.main() == 1
    report = json.loads(capsys.readouterr().out)
    assert report["http_attempted"] is False
    assert report["resolution"]["code"] == "no_lan_address"
