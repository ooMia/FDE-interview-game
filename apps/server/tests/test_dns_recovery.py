"""DNS recovery stays bound to the configured hostname and LAN."""

from ipaddress import IPv4Address

import pytest

from server import ollama_host
from server.ollama_host import HostResolutionError, resolve_windows_ollama_url

pytestmark = pytest.mark.unit


def test_system_dns_recovers_only_the_unique_lan_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ollama_host, "_discover_ipv4", lambda *args: set())
    calls = []

    def system(hostname: str) -> set[IPv4Address]:
        calls.append(hostname)
        return {IPv4Address("192.168.0.107"), IPv4Address("218.38.137.27")}

    monkeypatch.setattr(ollama_host, "_system_ipv4", system, raising=False)
    assert resolve_windows_ollama_url() == "http://192.168.0.107:11434"
    assert calls == ["sean.local"]


def test_dns_cannot_choose_between_multiple_lan_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ollama_host, "_discover_ipv4", lambda *args: set())
    monkeypatch.setattr(
        ollama_host,
        "_system_ipv4",
        lambda host: {IPv4Address("192.168.0.107"), IPv4Address("192.168.0.108")},
        raising=False,
    )
    with pytest.raises(HostResolutionError, match="found 2"):
        resolve_windows_ollama_url()
