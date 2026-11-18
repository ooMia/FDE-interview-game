from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.contracts import ApiError
from .api.errors import ollama_error_response
from .api.experiments import router as experiments_router
from .api.health import router as health_router
from .api.interviews import router as interviews_router
from .api.models import router as models_router
from .api.profiles import router as profiles_router
from .api.runtime import router as runtime_router
from .interview_sessions import InterviewOperationError
from .interview_storage import InterviewStorageError
from .ollama_gateway import OllamaCallError
from .profile_catalog import ProfileCatalogError
from .settings import get_settings


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    yield
    if hasattr(application.state, "interviews"):
        await application.state.interviews.close()


app = FastAPI(title=get_settings().api_title, lifespan=lifespan)


@app.exception_handler(InterviewOperationError)
async def handle_interview_error(
    request: Request, exc: InterviewOperationError
) -> JSONResponse:
    error = ApiError(code=exc.code, message=str(exc))
    return JSONResponse(
        status_code=exc.status_code, content=error.model_dump(mode="json")
    )


@app.exception_handler(InterviewStorageError)
async def handle_storage_error(
    request: Request, exc: InterviewStorageError
) -> JSONResponse:
    error = ApiError(code="storage_unavailable", message=str(exc))
    return JSONResponse(status_code=503, content=error.model_dump(mode="json"))


@app.exception_handler(OllamaCallError)
async def handle_ollama_error(request: Request, exc: OllamaCallError) -> JSONResponse:
    return ollama_error_response(exc)


@app.exception_handler(ProfileCatalogError)
async def handle_profile_catalog_error(
    request: Request, exc: ProfileCatalogError
) -> JSONResponse:
    error = ApiError(
        code="profile_unavailable", message="Profile catalog is unavailable."
    )
    return JSONResponse(status_code=503, content=error.model_dump(mode="json"))


app.include_router(health_router, prefix="/api")
app.include_router(runtime_router, prefix="/api")

app.include_router(profiles_router, prefix="/api")

app.include_router(interviews_router, prefix="/api")

app.include_router(models_router, prefix="/api")

app.include_router(experiments_router, prefix="/api")


def mount_web(application: FastAPI, directory: Path) -> None:
    """Serve the built client after API routes, when a build is available."""
    if (directory / "index.html").is_file():
        application.mount("/", StaticFiles(directory=directory, html=True), name="web")


mount_web(app, Path(__file__).resolve().parents[3] / "interview" / "dist")
