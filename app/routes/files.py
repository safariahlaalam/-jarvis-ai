"""Workspace Data Vault Upload & Proactive Auto-Brief endpoints (R2 + Backblaze B2)."""
from datetime import datetime, timezone
import json
import os
import uuid

from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile

from app.errors import not_configured_response
from app.orchestrator import JarvisOrchestrator
from app.security import declare_openapi_auth
from app.storage.cloud_storage import (
    build_manifest_key,
    build_object_key,
    get_archive_b2_client,
    get_primary_s3_client,
    inspect_and_extract_file,
    sanitize_workspace_id,
)

os.environ.setdefault("AWS_REQUEST_CHECKSUM_CALCULATION", "when_required")
os.environ.setdefault("AWS_RESPONSE_CHECKSUM_VALIDATION", "when_required")

router = APIRouter(dependencies=[Depends(declare_openapi_auth)])


@router.get("/api/files")
async def list_files(
    request: Request,
    workspace_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    client, bucket_name = get_primary_s3_client()
    if client is None:
        return not_configured_response(
            feature="files",
            message="Object storage is not configured for files.",
            request_id=request.state.request_id,
        )

    prefix = f"workspaces/{sanitize_workspace_id(workspace_id)}/files/" if workspace_id else ""

    try:
        response = client.list_objects_v2(Bucket=bucket_name, Prefix=prefix)
    except ClientError as exc:
        raise HTTPException(status_code=502, detail=f"Storage error: {exc}") from exc

    contents = [
        item
        for item in response.get("Contents", [])
        if "/manifests/" not in item["Key"]
    ]
    contents.sort(key=lambda item: item["LastModified"], reverse=True)
    page = contents[offset : offset + limit]

    files = [
        {
            "key": item["Key"],
            "size_bytes": item["Size"],
            "last_modified": item["LastModified"].isoformat(),
        }
        for item in page
    ]
    return {
        "files": files,
        "total": len(contents),
        "limit": limit,
        "offset": offset,
    }


@router.post("/api/files", status_code=201)
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    workspace_id: str | None = Form(default=None),
    folder: str | None = Form(default=None),
    auto_analyze: bool = Form(default=True),
):
    client, bucket_name = get_primary_s3_client()
    if client is None:
        return not_configured_response(
            feature="files",
            message="Object storage is not configured for files.",
            request_id=request.state.request_id,
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    safe_filename = os.path.basename(file.filename or "upload.bin")
    content_type = file.content_type or "application/octet-stream"
    effective_workspace = sanitize_workspace_id(workspace_id or folder)
    file_id = uuid.uuid4().hex

    object_key = build_object_key(effective_workspace, file_id, safe_filename)
    manifest_key = build_manifest_key(effective_workspace, file_id)
    uploaded_at = datetime.now(timezone.utc).isoformat()

    # Quality Gate 1: Extract structured data & check quality
    quality_report = inspect_and_extract_file(safe_filename, content_type, raw_bytes)
    manifest_payload = {
        "file_id": file_id,
        "workspace_id": effective_workspace,
        "object_key": object_key,
        "uploaded_at": uploaded_at,
        **quality_report,
    }

    try:
        # 1. Store raw document in active Cloudflare R2 workspace
        client.put_object(
            Bucket=bucket_name,
            Key=object_key,
            Body=raw_bytes,
            ContentType=content_type,
        )
        # 2. Store extracted intelligence manifest
        client.put_object(
            Bucket=bucket_name,
            Key=manifest_key,
            Body=json.dumps(manifest_payload, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
        )
    except ClientError as exc:
        raise HTTPException(status_code=502, detail=f"Upload failed: {exc}") from exc

    # 3. Mirror raw document to Backblaze B2 Cold Archive if configured
    archived_to_b2 = False
    b2_client, b2_bucket = get_archive_b2_client()
    if b2_client is not None and b2_bucket is not None:
        try:
            b2_client.put_object(
                Bucket=b2_bucket,
                Key=object_key,
                Body=raw_bytes,
                ContentType=content_type,
            )
            archived_to_b2 = True
        except ClientError:
            archived_to_b2 = False

    # 4. Proactive Auto-Brief: automatically run R.A.M.I diagnosis when uploaded to a Company Workspace
    auto_report_result = None
    if auto_analyze and effective_workspace != "general":
        try:
            orchestrator = JarvisOrchestrator()
            auto_report_result = await orchestrator.generate_auto_brief(
                workspace_id=effective_workspace,
                filename=safe_filename,
                quality_report=quality_report,
            )
        except Exception as exc:
            auto_report_result = {"error": f"Auto-analysis skipped: {exc}"}

    return {
        "key": object_key,
        "file_id": file_id,
        "workspace_id": effective_workspace,
        "filename": safe_filename,
        "content_type": content_type,
        "size_bytes": len(raw_bytes),
        "uploaded_at": uploaded_at,
        "archived_to_b2": archived_to_b2,
        "data_quality": {
            "status": quality_report.get("quality_status", "valid"),
            "warnings": quality_report.get("warnings", []),
            "row_count": quality_report.get("row_count"),
            "columns": quality_report.get("columns"),
            "numeric_column_totals": quality_report.get("numeric_column_totals"),
        },
        "auto_report": auto_report_result,
    }


@router.get("/api/files/download")
async def get_download_url(
    request: Request,
    key: str = Query(..., min_length=1),
):
    client, bucket_name = get_primary_s3_client()
    if client is None:
        return not_configured_response(
            feature="files",
            message="Object storage is not configured for files.",
            request_id=request.state.request_id,
        )

    try:
        url = client.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket_name, "Key": key},
            ExpiresIn=3600,
        )
    except ClientError as exc:
        raise HTTPException(status_code=502, detail=f"Presign failed: {exc}") from exc

    return {"key": key, "download_url": url, "expires_in_seconds": 3600}
