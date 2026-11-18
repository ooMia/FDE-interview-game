"""E1 smoke check: the real compiled UI and API respond on one TCP origin."""

import asyncio
import re
import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn

from server.main import app

pytestmark = pytest.mark.integration


def test_compiled_web_assets_and_api_share_one_http_origin() -> None:
    dist = Path(__file__).resolve().parents[2] / "interview" / "dist"
    if not (dist / "index.html").is_file():
        pytest.skip("E1 requires a built apps/interview/dist; build the client first")

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(
            app, host="127.0.0.1", port=port, log_level="error", lifespan="off"
        )
    )
    failures: list[Exception] = []

    def serve() -> None:
        try:
            asyncio.run(server.serve(sockets=[listener]))
        except Exception as exc:
            failures.append(exc)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.025)
        assert server.started, f"HTTP server failed to start: {failures!r}"

        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", timeout=5, trust_env=False
        ) as client:
            health = client.get("/api/health")
            assert health.status_code == 200
            assert health.json() == {"status": "ok"}

            index = client.get("/")
            assert index.status_code == 200
            assert "text/html" in index.headers["content-type"]
            assert "<title>FDE Interview</title>" in index.text

            assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', index.text)
            assert any(path.endswith(".js") for path in assets), assets
            assert any(path.endswith(".css") for path in assets), assets
            for path in assets:
                response = client.get(path)
                assert response.status_code == 200, path
                assert response.content, path
                if path.endswith(".js"):
                    assert "javascript" in response.headers["content-type"], path
                elif path.endswith(".css"):
                    assert "text/css" in response.headers["content-type"], path

            assert client.get("/api/not-a-route").status_code == 404
            assert client.get("/.env").status_code == 404
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        listener.close()
        assert not thread.is_alive(), "E1 smoke server did not stop"
