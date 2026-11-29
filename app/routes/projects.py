"""Company Workspaces (formerly Projects) API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Request

from app.database.connection import (
    create_workspace_record,
    delete_workspace_record,
    fetch_workspace_history,
    get_database_url,
    list_all_workspaces,
)
from app.errors import not_configured_response
from app.schemas import WorkspaceCreateRequest
from app.security import declare_openapi_auth
from app.storage.cloud_storage import load_workspace_vault
from services.financial_engine import IRAQ_SECTOR_PLAYBOOKS

router = APIRouter(dependencies=[Depends(declare_openapi_auth)])


@router.get("/api/sectors")
async def list_supported_sectors():
    """Return Iraqi & Global supported commercial sectors for Workspace creation."""
    sectors = [
        {
            "code": code,
            "name_ar": data["sector_name_ar"],
            "name_en": data["sector_name_en"],
            "core_kpis": data["core_kpis"],
        }
        for code, data in IRAQ_SECTOR_PLAYBOOKS.items()
    ]
    return {"sectors": sectors}


@router.get("/api/projects")
async def list_workspaces(request: Request):
    if not get_database_url():
        return not_configured_response(
            feature="workspaces",
            message="PostgreSQL DATABASE_URL is not configured.",
            request_id=request.state.request_id,
        )
    try:
        items = list_all_workspaces()
        formatted = [
            {
                "id": str(item.get("id")),
                "name": item.get("name") or item.get("title") or "مساحة عمل",
                "description": item.get("description") or "",
                "industry": item.get("industry") or "general",
                "location": item.get("location") or "العراق",
                "currency": item.get("currency") or "IQD",
                "status": item.get("status") or "active",
                "reports_count": int(item.get("reports_count") or 0),
                "messages_count": int(item.get("messages_count") or 0),
                "created_at": str(item.get("created_at") or ""),
            }
            for item in items
        ]
        return {"projects": formatted, "workspaces": formatted, "total": len(formatted)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Database error: {exc}") from exc


@router.post("/api/projects", status_code=201)
async def create_workspace(request: Request, payload: WorkspaceCreateRequest):
    if not get_database_url():
        return not_configured_response(
            feature="workspaces",
            message="PostgreSQL DATABASE_URL is not configured.",
            request_id=request.state.request_id,
        )
    try:
        created = create_workspace_record(
            name=payload.name,
            description=payload.description,
            industry=payload.industry,
            location=payload.location,
            currency=payload.currency,
            status=payload.status,
        )
        ws_out = {
            "id": str(created.get("id")),
            "name": created.get("name") or payload.name,
            "description": created.get("description") or payload.description,
            "industry": created.get("industry") or payload.industry,
            "location": created.get("location") or payload.location,
            "currency": created.get("currency") or payload.currency,
            "status": created.get("status") or "active",
            "reports_count": 0,
            "messages_count": 0,
            "created_at": str(created.get("created_at") or ""),
        }
        return {"project": ws_out, "workspace": ws_out}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to create workspace: {exc}") from exc


@router.get("/api/projects/{workspace_id}/overview")
async def get_workspace_overview(request: Request, workspace_id: str):
    """Return isolated Company Workspace profile, Data Vault files, Auto-Reports, and Chat History."""
    if not get_database_url():
        return not_configured_response(
            feature="workspaces",
            message="PostgreSQL DATABASE_URL is not configured.",
            request_id=request.state.request_id,
        )
    try:
        history_data = fetch_workspace_history(workspace_id, limit=15)
        workspace = history_data.get("workspace")
        if not workspace:
            raise HTTPException(status_code=404, detail="Company workspace not found.")

        vault = load_workspace_vault(workspace_id=workspace_id, max_manifests=12)
        manifests_by_name = {
            m.get("filename"): m for m in (vault.get("manifests") or []) if m.get("filename")
        }

        enriched_files = []
        for f in vault.get("files") or []:
            # Strip UUID prefix if present to match original filename
            raw_name = f["filename"]
            manifest = manifests_by_name.get(raw_name)
            enriched_files.append(
                {
                    **f,
                    "quality_status": (manifest or {}).get("quality_status", "valid"),
                    "warnings": (manifest or {}).get("warnings", []),
                    "row_count": (manifest or {}).get("row_count"),
                    "columns": (manifest or {}).get("columns", []),
                }
            )

        reports = [
            {
                **r,
                "created_at": str(r.get("created_at") or ""),
            }
            for r in (history_data.get("reports") or [])
        ]

        return {
            "workspace": {
                "id": str(workspace.get("id")),
                "name": workspace.get("name") or workspace.get("title") or "شركة",
                "description": workspace.get("description") or "",
                "industry": workspace.get("industry") or "general",
                "location": workspace.get("location") or "العراق",
                "currency": workspace.get("currency") or "IQD",
                "status": workspace.get("status") or "active",
            },
            "files": enriched_files,
            "reports": reports,
            "messages": history_data.get("messages") or [],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to load workspace overview: {exc}") from exc


@router.delete("/api/projects/{workspace_id}")
async def delete_workspace(request: Request, workspace_id: str):
    if not get_database_url():
        return not_configured_response(
            feature="workspaces",
            message="PostgreSQL DATABASE_URL is not configured.",
            request_id=request.state.request_id,
        )
    deleted = delete_workspace_record(workspace_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return {"deleted": True, "workspace_id": workspace_id}
