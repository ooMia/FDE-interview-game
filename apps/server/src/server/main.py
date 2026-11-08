from fastapi import FastAPI

from .api.experiments import router as experiments_router
from .api.health import router as health_router
from .api.interviews import router as interviews_router
from .api.models import router as models_router
from .api.profiles import router as profiles_router
from .settings import get_settings

app = FastAPI(title=get_settings().api_title)

app.include_router(health_router, prefix="/api")

app.include_router(profiles_router, prefix="/api")

app.include_router(interviews_router, prefix="/api")

app.include_router(models_router, prefix="/api")

app.include_router(experiments_router, prefix="/api")
