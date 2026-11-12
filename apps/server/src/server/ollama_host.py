"""Discover Windows Ollama without treating a DNS miss as a server failure."""

import errno
import socket
import sys
from ipaddress import IPv4Address

from zeroconf import (
    AddressResolverIPv4,  # pyright: ignore[reportPrivateImportUsage]
    IPVersion,
    Zeroconf,
)
from zeroconf import Error as ZeroconfError

from .settings import get_settings


class HostResolutionError(RuntimeError):
    """A local discovery/selection failure, before any Ollama HTTP request."""

    code: str
    addresses: tuple[str, ...]

    def __init__(
        self, code: str, message: str, addresses: tuple[str, ...] = ()
    ) -> None:
        super().__init__(message)
        self.code = code
        self.addresses = addresses


def _discover_ipv4(hostname: str, observation_seconds: float) -> set[IPv4Address]:
    try:
        with Zeroconf(ip_version=IPVersion.V4Only) as zc:
            resolver = AddressResolverIPv4(hostname.rstrip(".") + ".")
            # The library timeout is milliseconds, not seconds.
            if not resolver.request(zc, observation_seconds * 1000):
                return set()
            return {
                IPv4Address(ip) for ip in resolver.parsed_addresses(IPVersion.V4Only)
            }
    except (OSError, ZeroconfError) as exc:
        code = (
            "discovery_permission_denied"
            if isinstance(exc, OSError) and exc.errno in (errno.EPERM, errno.EACCES)
            else "discovery_failed"
        )
        raise HostResolutionError(
            code, f"mDNS discovery failed for {hostname}: {exc}"
        ) from exc


def _system_ipv4(hostname: str) -> set[IPv4Address]:
    """Same-host OS resolver fallback; callers still enforce unique LAN choice."""
    try:
        return {
            IPv4Address(row[4][0])
            for row in socket.getaddrinfo(
                hostname, None, family=socket.AF_INET, type=socket.SOCK_STREAM
            )
        }
    except OSError:
        return set()


def resolve_windows_ollama_url(*, observation_seconds: float | None = None) -> str:
    """Select one usable configured LAN IPv4, with no IP fallback.

    Try mDNS first, then the same hostname through the system DNS resolver.
    observation_seconds is the query timeout; resolution may finish earlier.
    HostResolutionError codes distinguish discovery, no candidate and ambiguity.
    """
    settings = get_settings()
    if observation_seconds is None:
        observation_seconds = settings.ollama_discovery_timeout_seconds
    if not 0 < observation_seconds <= 60:
        raise ValueError("observation_seconds must be in (0, 60]")
    hostname = settings.ollama_hostname
    network = settings.ollama_ipv4_network
    addresses = _discover_ipv4(hostname, observation_seconds)
    if not any(
        address in network
        and address not in (network.network_address, network.broadcast_address)
        for address in addresses
    ):
        addresses.update(_system_ipv4(hostname))
    candidates = sorted(
        address
        for address in addresses
        if address in network
        and address not in (network.network_address, network.broadcast_address)
    )
    observed = tuple(map(str, sorted(addresses)))
    if len(candidates) != 1:
        code = "no_lan_address" if not candidates else "ambiguous_lan_address"
        raise HostResolutionError(
            code,
            f"Expected one usable IPv4 for {hostname} in {network}; "
            f"found {len(candidates)}; observed: {', '.join(observed) or 'none'}",
            observed,
        )
    return f"{settings.ollama_scheme}://{candidates[0]}:{settings.ollama_port}"


if __name__ == "__main__":
    try:
        print(resolve_windows_ollama_url())
    except HostResolutionError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        sys.exit(1)
