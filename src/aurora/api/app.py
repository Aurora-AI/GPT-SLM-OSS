from __future__ import annotations

from fastapi import FastAPI

from .routes import admin_memory as admin_routes
from .routes import health as health_routes
from .routes import memory as memory_routes
from .routes import metrics as metrics_routes


def create_app() -> FastAPI:
    app = FastAPI(title="Aurora API")
    
    @app.get("/health")
    def health_check():
        return {"status": "ok"}
    
    app.include_router(memory_routes.router)
    app.include_router(metrics_routes.router)
    app.include_router(health_routes.router)
    app.include_router(admin_routes.router)
    return app

app = create_app()