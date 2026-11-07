from fastapi import FastAPI

from server.api.health import router as health_router

app = FastAPI(title="FDE Interview API")

app.include_router(health_router, prefix="/api")