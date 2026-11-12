"""One local service serves the real web build and retains the API routes."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


def test_web_build_is_served_without_shadowing_the_api(tmp_path: Path) -> None:
    from server.api.health import router
    from server.main import mount_web

    (tmp_path / "index.html").write_text("<html>FDE service</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("window.fde=true;")
    app = FastAPI()
    app.include_router(router, prefix="/api")
    mount_web(app, tmp_path)
    with TestClient(app) as client:
        assert client.get("/").text == "<html>FDE service</html>"
        assert client.get("/assets/app.js").text == "window.fde=true;"
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/api/unknown").status_code == 404


def test_api_still_runs_before_the_first_web_build(tmp_path: Path) -> None:
    from server.api.health import router
    from server.main import mount_web

    app = FastAPI()
    app.include_router(router, prefix="/api")
    mount_web(app, tmp_path / "not-built")
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/").status_code == 404
