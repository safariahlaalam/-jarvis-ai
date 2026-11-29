"""Health check endpoints for LOGOS / R.A.M.I backend."""
import os
from fastapi import APIRouter
from app.database.connection import database_component_status

router = APIRouter(tags=["health"])


def _build_health() -> dict:
    return {
        "status": "ok",
        "service": "LOGOS R.A.M.I Backend",
        "database": database_component_status(),
        "auth_configured": bool(os.getenv("SERVICE_TOKEN", "").strip()),
    }


@router.get("/api/health")
def get_api_health() -> dict:
    return _build_health()


@router.get("/health")
def get_health() -> dict:
    return _build_health()
