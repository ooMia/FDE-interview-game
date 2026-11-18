"""The old origin only serves the explicit user-controlled drafts transfer page."""

import socket
import subprocess
import time
from pathlib import Path

import httpx


def test_old_origin_only_serves_transfer_page():
    app = Path(__file__).resolve().parents[2]
    with socket.socket() as socket_probe:
        socket_probe.bind(("127.0.0.1", 0))
        port = socket_probe.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    with subprocess.Popen(
        ["node", "scripts/serve-transfer.mjs", "--origin", origin],
        cwd=app,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    ) as process:
        try:
            with httpx.Client(base_url=origin, trust_env=False, timeout=2) as client:
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    try:
                        response = client.get("/draft-transfer.html")
                        break
                    except httpx.ConnectError:
                        assert process.poll() is None
                        time.sleep(0.03)
                else:
                    raise AssertionError("Draft transfer server did not start")
                assert response.status_code == 200
                assert (
                    response.content
                    == (app / "public/draft-transfer.html").read_bytes()
                )
                for path in ("/", "/.env", "/api/health", "/assets/index.js"):
                    assert client.get(path).status_code == 404
                assert client.post("/draft-transfer.html").status_code == 404
                assert (
                    client.get(
                        "/draft-transfer.html", headers={"host": "example.invalid"}
                    ).status_code
                    == 404
                )
        finally:
            process.terminate()
            process.wait(timeout=5)
