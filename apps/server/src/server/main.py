from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .api.errors import ollama_error_response
from .api.experiments import router as experiments_router
from .api.health import router as health_router
from .api.interviews import router as interviews_router
from .api.models import router as models_router
from .api.profiles import router as profiles_router
from .ollama_gateway import OllamaCallError
from .settings import get_settings

app = FastAPI(title=get_settings().api_title)


@app.exception_handler(OllamaCallError)
async def handle_ollama_error(request: Request, exc: OllamaCallError) -> JSONResponse:
    return ollama_error_response(exc)


app.include_router(health_router, prefix="/api")

app.include_router(profiles_router, prefix="/api")

app.include_router(interviews_router, prefix="/api")

app.include_router(models_router, prefix="/api")

app.include_router(experiments_router, prefix="/api")
