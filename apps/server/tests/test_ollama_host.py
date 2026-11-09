import socket
import subprocess
from ipaddress import IPv4Address
from typing import Never, Self, TypedDict

import pytest
from zeroconf import IPVersion

import server.ollama_host as host
from server.settings import get_settings

pytestmark = pytest.mark.unit


class MdnsState(TypedDict):
    answers: list[str]
    found: bool
    closed: bool
    calls: list[float]
    ip_version: IPVersion
    name: str
    error: OSError | None


@pytest.fixture
def mdns(monkeypatch: pytest.MonkeyPatch) -> MdnsState:
    settings = get_settings()
    address = str(settings.ollama_ipv4_network.network_address + 1)
    state: MdnsState = {
        "answers": [address],
        "found": True,
        "closed": False,
        "calls": [],
        "ip_version": IPVersion.V4Only,
        "name": "",
        "error": None,
    }

    class Zeroconf:
        def __init__(self, *, ip_version: IPVersion) -> None:
            state["ip_version"] = ip_version

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            state["closed"] = True

    class Resolver:
        def __init__(self, name: str) -> None:
            state["name"] = name

        def request(self, zc: object, timeout: float) -> bool:
            state["calls"].append(timeout)
            error = state["error"]
            if error is not None:
                raise error
            return state["found"]

        def parsed_addresses(self, version: IPVersion) -> list[str]:
            return state["answers"]

    monkeypatch.setattr(host, "Zeroconf", Zeroconf, raising=False)
    monkeypatch.setattr(host, "AddressResolverIPv4", Resolver, raising=False)
    return state


def test_resolution_requires_no_os_commands_or_system_dns(
    monkeypatch: pytest.MonkeyPatch, mdns: MdnsState
) -> None:
    def forbidden(*args: object, **kwargs: object) -> Never:
        raise AssertionError("OS resolver and commands must not be used")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    settings = get_settings()
    assert (
        host.resolve_windows_ollama_url()
        == f"{settings.ollama_scheme}://{mdns['answers'][0]}:{settings.ollama_port}"
    )
    assert mdns["name"] == settings.ollama_hostname.rstrip(".") + "."
    assert mdns["calls"] == [settings.ollama_discovery_timeout_seconds * 1000]
    assert mdns["closed"]


def test_filters_deduplicates_and_queries_again(mdns: MdnsState) -> None:
    settings = get_settings()
    network = settings.ollama_ipv4_network
    first, second = str(network.network_address + 1), str(network.network_address + 2)
    outside = str(IPv4Address(int(network.network_address) ^ (1 << 31)))
    mdns["answers"] = [outside, first, first]
    assert (
        host.resolve_windows_ollama_url()
        == f"{settings.ollama_scheme}://{first}:{settings.ollama_port}"
    )
    mdns["answers"] = [second]
    assert (
        host.resolve_windows_ollama_url(observation_seconds=2)
        == f"{settings.ollama_scheme}://{second}:{settings.ollama_port}"
    )
    assert mdns["calls"] == [settings.ollama_discovery_timeout_seconds * 1000, 2000]


@pytest.mark.parametrize(
    ("addresses", "code"),
    [
        ([], "no_lan_address"),
        (["218.38.137.27"], "no_lan_address"),
        (["192.168.1.105"], "no_lan_address"),
        (["192.168.0.0"], "no_lan_address"),
        (["192.168.0.255"], "no_lan_address"),
        (["192.168.0.105", "192.168.0.106"], "ambiguous_lan_address"),
    ],
)
def test_selection_failure_is_not_http_failure(
    mdns: MdnsState, addresses: list[str], code: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # These addresses exercise selection within this explicit scenario network.
    monkeypatch.setenv("FDE_OLLAMA_IPV4_NETWORK", "192.168.0.0/24")
    mdns["answers"] = addresses
    with pytest.raises(host.HostResolutionError) as result:
        host.resolve_windows_ollama_url()
    assert result.value.code == code
    assert mdns["closed"]


def test_query_timeout_has_no_ip_fallback(mdns: MdnsState) -> None:
    mdns["found"] = False
    with pytest.raises(host.HostResolutionError) as result:
        host.resolve_windows_ollama_url()
    assert result.value.code == "no_lan_address"
    assert mdns["closed"]


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (PermissionError(1, "denied"), "discovery_permission_denied"),
        (OSError("multicast unavailable"), "discovery_failed"),
    ],
)
def test_discovery_socket_failure_is_distinct_and_closes(
    mdns: MdnsState, error: OSError, code: str
) -> None:
    mdns["error"] = error
    with pytest.raises(host.HostResolutionError) as result:
        host.resolve_windows_ollama_url()
    assert result.value.code == code
    assert mdns["closed"]


@pytest.mark.parametrize("timeout", [0, -1, 61, float("nan"), float("inf")])
def test_invalid_timeout_is_rejected_before_network(
    mdns: MdnsState, timeout: float
) -> None:
    with pytest.raises(ValueError):
        host.resolve_windows_ollama_url(observation_seconds=timeout)
    assert mdns["calls"] == []


def test_host_network_scheme_and_port_come_from_environment(
    mdns: MdnsState, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FDE_OLLAMA_HOSTNAME", "different.local")
    monkeypatch.setenv("FDE_OLLAMA_IPV4_NETWORK", "10.2.3.0/24")
    monkeypatch.setenv("FDE_OLLAMA_PORT", "12345")
    monkeypatch.setenv("FDE_OLLAMA_SCHEME", "https")
    monkeypatch.setenv("FDE_OLLAMA_DISCOVERY_TIMEOUT_SECONDS", "3")
    mdns["answers"] = ["192.168.0.105", "10.2.3.7"]
    assert host.resolve_windows_ollama_url() == "https://10.2.3.7:12345"
    assert mdns["name"] == "different.local."
    assert mdns["calls"] == [3000]
