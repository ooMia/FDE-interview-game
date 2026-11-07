"""Resolve the Windows Ollama host through the OS resolver (mDNS on macOS)."""

import socket
import sys
from ipaddress import IPv4Address, IPv4Network


def resolve_windows_ollama_url() -> str:
    """Resolve sean.local afresh; require one usable IPv4 in 192.168.0.0/24.

    Raise RuntimeError on DNS failure, missing LAN address or ambiguity.
    Resolution uses the OS resolver's timeout policy; HTTP timeouts are separate.
    """
    hostname = "sean.local"
    network = IPv4Network("192.168.0.0/24")
    try:
        results = socket.getaddrinfo(
            hostname, 11434, socket.AF_INET, socket.SOCK_STREAM
        )
    except socket.gaierror as exc:
        raise RuntimeError(f"Cannot resolve Windows Ollama host {hostname}: {exc}") from exc

    addresses = {IPv4Address(result[4][0]) for result in results}
    candidates = sorted(
        address for address in addresses
        if address in network
        and address not in (network.network_address, network.broadcast_address)
    )
    if len(candidates) != 1:
        raise RuntimeError(
            f"Expected one usable IPv4 for {hostname} in {network}; "
            f"found {len(candidates)}: {', '.join(map(str, candidates)) or 'none'}"
        )
    return f"http://{candidates[0]}:11434"


if __name__ == "__main__":
    try:
        print(resolve_windows_ollama_url())
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
