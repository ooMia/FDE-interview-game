"""Local application entry point. Only the built client is exposed over HTTP."""

import os
import sys
from pathlib import Path

from history import import_history
from server.settings import get_settings
from starlette.middleware.trustedhost import TrustedHostMiddleware


def configure_runtime(app_dir: Path) -> None:
    apps = app_dir.parent
    if not os.environ.get("FDE_INTERVIEW_DB_PATH"):
        target = app_dir / "var/interviews.sqlite3"
        # Legacy uvicorn was started in apps/server. Absolute paths selected in
        # its dotenv also retain their original meaning.
        sources = {
            "practice": apps / "practice/var/interviews.sqlite3",
            "web": apps / "server" / get_settings().interview_db_path,
        }
        import_history(target, sources)
        os.environ["FDE_INTERVIEW_DB_PATH"] = str(target)
    if not os.environ.get("FDE_PROVIDER_ENV_FILE"):
        for candidate in (app_dir / ".env", apps / "practice/.env"):
            if candidate.is_file():
                os.environ["FDE_PROVIDER_ENV_FILE"] = str(candidate)
                break
    os.environ["FDE_PROFILE_CATALOG_SCOPE"] = "all"
    os.environ["FDE_PROFILE_CONTENT_DIR"] = str(apps.parent / "content/jd-research")


def main() -> None:
    import uvicorn

    app_dir = Path(__file__).resolve().parents[1]
    if not (app_dir / "dist/index.html").is_file():
        raise RuntimeError(
            "연습실 빌드가 없습니다. 저장소 루트에서 실행 명령을 다시 시작하세요."
        )
    configure_runtime(app_dir)
    from server.main import app

    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"]
    )
    port = int(sys.argv[1])
    print(f"FDE 면접 연습실 http://127.0.0.1:{port}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
