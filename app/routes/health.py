
"""Minimal public health check endpoints for LOGOS."""
from fastapi import APIRouter

router = APIRouter(tags=["health"])


def _build_health() -> dict:
    # Public liveness only.
    # Never expose internal configuration.
    return {
        "status": "ok",
        "service": "LOGOS R.A.M.I Backend",
    }


@router.get("/api/health")
def get_api_health() -> dict:
    return _build_health()


@router.get("/health")
def get_health() -> dict:
    return _build_health()
