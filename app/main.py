
"""FastAPI application entrypoint for LOGOS."""
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse

from app.config import get_settings
from app.database.connection import ensure_workspace_schema
from app.middleware import register_middlewares
from app.errors import register_exception_handlers
from app.routes import chat, files, health, projects


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        ensure_workspace_schema()
    except Exception:
        # Database initialization is optional.
        pass
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="R.A.M.I — Financial & Business Intelligence Consulting System",
        version=settings.service_version,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        lifespan=lifespan,
    )

    # Authentication middleware is mandatory.
    # Never start without it.
    register_middlewares(app, settings)

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(projects.router)
    app.include_router(files.router)
    app.include_router(chat.router)

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        if os.path.exists("index.html"):
            return FileResponse("index.html")

        return JSONResponse({
            "service": settings.service_name,
            "version": settings.service_version,
            "status": "online",
        })

    return app


app = create_app()
