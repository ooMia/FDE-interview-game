from fastapi import FastAPI

from server.api.health import router as health_router

from server.settings import get_settings

app = FastAPI(title=get_settings().api_title)

app.include_router(health_router, prefix="/api")
