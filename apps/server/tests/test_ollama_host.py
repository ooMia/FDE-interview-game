import socket

import pytest

from server.ollama_host import resolve_windows_ollama_url


def answers(*addresses):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (ip, 11434)) for ip in addresses]


def test_selects_only_the_requested_lan_and_resolves_again(monkeypatch):
    responses = iter([
        answers('218.38.137.27', '192.168.0.105', '192.168.0.105'),
        answers('192.168.0.106'),
    ])
    monkeypatch.setattr(socket, 'getaddrinfo', lambda *args: next(responses))
    assert resolve_windows_ollama_url() == 'http://192.168.0.105:11434'
    assert resolve_windows_ollama_url() == 'http://192.168.0.106:11434'


@pytest.mark.parametrize('addresses', [[], ['218.38.137.27'], ['192.168.1.105'], ['192.168.0.0'], ['192.168.0.255'], ['192.168.0.105', '192.168.0.106']])
def test_rejects_missing_or_ambiguous_usable_lan_address(monkeypatch, addresses):
    monkeypatch.setattr(socket, 'getaddrinfo', lambda *args: answers(*addresses))
    with pytest.raises(RuntimeError):
        resolve_windows_ollama_url()


def test_reports_name_resolution_failure(monkeypatch):
    def fail(*args):
        raise socket.gaierror('not found')
    monkeypatch.setattr(socket, 'getaddrinfo', fail)
    with pytest.raises(RuntimeError, match='sean.local'):
        resolve_windows_ollama_url()
