"""FastAPI application entrypoint for Jarvis / R.A.M.I on Vercel."""
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.config import get_settings
from app.database.connection import ensure_workspace_schema
from app.routes import chat, files, health, projects


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        ensure_workspace_schema()
    except Exception:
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

    origins = settings.cors_origins or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    try:
        from app.middleware import register_middlewares
        register_middlewares(app)
    except Exception:
        @app.middleware("http")
        async def _ensure_request_id(request, call_next):
            if not getattr(request.state, "request_id", None):
                import uuid
                request.state.request_id = uuid.uuid4().hex
            return await call_next(request)

    try:
        from app.errors import register_exception_handlers
        register_exception_handlers(app)
    except Exception:
        pass

    app.include_router(health.router)
    app.include_router(projects.router)
    app.include_router(files.router)
    app.include_router(chat.router)

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        if os.path.exists("index.html"):
            return FileResponse("index.html")
        return JSONResponse(
            {
                "service": settings.service_name,
                "version": settings.service_version,
                "status": "online",
            }
        )

    return app


app = create_app()
