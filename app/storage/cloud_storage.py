"""Cloudflare R2 & Backblaze B2 workspace storage, extraction, and Quality Gate 1."""
import csv
import io
import json
import os
from pathlib import PurePosixPath
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

import boto3
from botocore.config import Config

from app.config import Settings

os.environ.setdefault("AWS_REQUEST_CHECKSUM_CALCULATION", "when_required")
os.environ.setdefault("AWS_RESPONSE_CHECKSUM_VALIDATION", "when_required")

_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]+$")
_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]")


def sanitize_workspace_id(raw_workspace: str | None) -> str:
    if not raw_workspace:
        return "general"
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", raw_workspace.strip()).strip("_")
    return cleaned[:64] if cleaned else "general"


def build_object_key(workspace_id: str, file_id: str, filename: str) -> str:
    if not workspace_id or not _SAFE_ID.match(workspace_id):
        raise ValueError("Invalid workspace_id")
    if not file_id or not _SAFE_ID.match(file_id):
        raise ValueError("Invalid file_id")

    raw_name = PurePosixPath(filename.replace("\\", "/")).name
    sanitized_name = _UNSAFE_FILENAME_CHARS.sub("_", raw_name).lstrip(".")
    if not sanitized_name:
        raise ValueError("Invalid filename")

    return f"workspaces/{workspace_id}/files/{file_id}/{sanitized_name}"


def build_manifest_key(workspace_id: str, file_id: str) -> str:
    safe_ws = sanitize_workspace_id(workspace_id)
    if not file_id or not _SAFE_ID.match(file_id):
        raise ValueError("Invalid file_id")
    return f"workspaces/{safe_ws}/manifests/{file_id}.json"


def storage_component_status(settings: Settings) -> str:
    return "configured" if settings.r2_configured else "not_configured"


def get_primary_s3_client():
    access_key = os.getenv("R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
    bucket_name = os.getenv("R2_BUCKET_NAME", "").strip()
    endpoint_url = os.getenv("R2_ENDPOINT_URL", "").strip()

    if not all([access_key, secret_key, bucket_name, endpoint_url]):
        return None, None

    client = boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
        ),
    )
    return client, bucket_name


def get_archive_b2_client():
    key_id = os.getenv("B2_KEY_ID", "").strip()
    app_key = os.getenv("B2_APPLICATION_KEY", "").strip()
    bucket_name = os.getenv("B2_BUCKET_NAME", "").strip()
    endpoint_url = os.getenv("B2_ENDPOINT_URL", "").strip()

    if not all([key_id, app_key, bucket_name, endpoint_url]):
        return None, None

    client = boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=key_id,
        aws_secret_access_key=app_key,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
        ),
    )
    return client, bucket_name


def _extract_xlsx_rows(raw_bytes: bytes, max_rows: int = 350) -> list[list[str]]:
    rows: list[list[str]] = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall(".//{*}si"):
                text_parts = [t.text or "" for t in si.findall(".//{*}t")]
                shared_strings.append("".join(text_parts))

        sheet_files = sorted(
            name
            for name in zf.namelist()
            if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
        )
        if not sheet_files:
            return rows

        sheet_root = ET.fromstring(zf.read(sheet_files[0]))
        for row_el in sheet_root.findall(".//{*}sheetData/{*}row")[:max_rows]:
            row_vals: list[str] = []
            for cell in row_el.findall("{*}c"):
                cell_type = cell.attrib.get("t", "")
                val_el = cell.find("{*}v")
                if cell_type == "s" and val_el is not None and val_el.text:
                    idx = int(val_el.text)
                    row_vals.append(shared_strings[idx] if 0 <= idx < len(shared_strings) else "")
                elif cell_type == "inlineStr":
                    t_el = cell.find(".//{*}t")
                    row_vals.append((t_el.text or "") if t_el is not None else "")
                elif val_el is not None and val_el.text is not None:
                    row_vals.append(val_el.text)
                else:
                    row_vals.append("")
            if any(v.strip() for v in row_vals):
                rows.append(row_vals)
    return rows


def _analyze_tabular_rows(rows: list[list[str]]) -> dict[str, Any]:
    if not rows:
        return {
            "quality_status": "invalid",
            "warnings": ["الملف لا يحتوي على صفوف بيانات مقروءة."],
            "row_count": 0,
            "columns": [],
            "numeric_column_totals": {},
            "sample_rows": [],
        }

    headers = [h.strip() or f"col_{i+1}" for i, h in enumerate(rows[0])]
    data_rows = rows[1:]
    total_rows = len(data_rows)
    missing_cells = 0
    duplicate_rows = 0
    seen_rows: set[tuple[str, ...]] = set()
    numeric_totals: dict[str, float] = {}
    anomalies: list[str] = []

    for r_idx, row in enumerate(data_rows, start=2):
        padded = row + [""] * max(0, len(headers) - len(row))
        row_sig = tuple(c.strip() for c in padded[: len(headers)])
        if row_sig in seen_rows:
            duplicate_rows += 1
        else:
            seen_rows.add(row_sig)

        for c_idx, col_name in enumerate(headers):
            val = padded[c_idx].strip()
            if val == "" or val.lower() in ("null", "none", "nan", "n/a", "-"):
                missing_cells += 1
                continue
            cleaned_num = val.replace(",", "").replace("$", "").replace("€", "")
            try:
                num = float(cleaned_num)
                numeric_totals[col_name] = round(numeric_totals.get(col_name, 0.0) + num, 2)
                if num < 0 and len(anomalies) < 5:
                    anomalies.append(f"الصف {r_idx} ({col_name}={num})")
            except ValueError:
                pass

    warnings: list[str] = []
    if total_rows == 0:
        warnings.append("يوجد صف عناوين فقط دون صفوف بيانات فعلية.")
    if missing_cells > 0:
        warnings.append(f"تم رصد {missing_cells} خلية مفقودة أو فارغة في الجدول.")
    if duplicate_rows > 0:
        warnings.append(f"تم رصد {duplicate_rows} صف مكرر بالكامل.")
    if anomalies:
        warnings.append(f"قيم سالبة أو غير اعتيادية: {', '.join(anomalies)}.")

    sample_records = [
        dict(zip(headers, (r + [""] * len(headers))[: len(headers)]))
        for r in data_rows[:15]
    ]

    return {
        "quality_status": "needs_review" if warnings else "valid",
        "warnings": warnings,
        "row_count": total_rows,
        "columns": headers,
        "missing_cells": missing_cells,
        "duplicate_rows": duplicate_rows,
        "numeric_column_totals": numeric_totals,
        "sample_rows": sample_records,
    }


def inspect_and_extract_file(
    filename: str, content_type: str, raw_bytes: bytes
) -> dict[str, Any]:
    """Quality Gate 1: Extract structured metrics & flag data quality issues upon upload."""
    ext = PurePosixPath(filename).suffix.lower()
    result: dict[str, Any] = {
        "filename": filename,
        "extension": ext,
        "content_type": content_type,
        "size_bytes": len(raw_bytes),
    }

    try:
        if ext in (".csv", ".tsv"):
            text = raw_bytes.decode("utf-8-sig", errors="replace")
            delimiter = "\t" if ext == ".tsv" else ","
            reader = csv.reader(io.StringIO(text), delimiter=delimiter)
            rows = [r for r in list(reader)[:350] if any(c.strip() for c in r)]
            result.update(_analyze_tabular_rows(rows))
        elif ext == ".xlsx":
            rows = _extract_xlsx_rows(raw_bytes, max_rows=350)
            result.update(_analyze_tabular_rows(rows))
        elif ext == ".json":
            parsed = json.loads(raw_bytes.decode("utf-8", errors="replace"))
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
                headers = list(parsed[0].keys())
                rows = [headers] + [
                    [str(item.get(h, "")) for h in headers] for item in parsed[:300]
                ]
                result.update(_analyze_tabular_rows(rows))
            else:
                result["quality_status"] = "valid"
                result["warnings"] = []
                result["text_excerpt"] = json.dumps(parsed, ensure_ascii=False)[:4500]
        elif ext in (".txt", ".md", ".log"):
            text = raw_bytes.decode("utf-8", errors="replace").strip()
            result["quality_status"] = "valid" if text else "invalid"
            result["warnings"] = [] if text else ["المستند النصي فارغ."]
            result["text_excerpt"] = text[:6000]
        elif ext == ".pdf":
            raw_text = re.findall(rb"\(([^\(\)]{3,200})\)", raw_bytes)
            extracted = " ".join(
                chunk.decode("utf-8", errors="ignore") for chunk in raw_text[:300]
            ).strip()
            result["quality_status"] = "needs_review"
            result["warnings"] = [
                "تم حفظ ملف PDF: يُفضّل رفع نسخة Excel أو CSV لضمان تدقيق حسابي آلي لكل صف."
            ]
            result["text_excerpt"] = (
                extracted[:4500] if extracted else "تم حفظ مستند PDF في خزنة مساحة العمل."
            )
        else:
            result["quality_status"] = "needs_review"
            result["warnings"] = [f"صيغة '{ext}' محفوظة في الخزنة لكنها غير مدعومة للتحليل الجدولي الآلي."]
    except Exception as exc:
        result["quality_status"] = "needs_review"
        result["warnings"] = [f"تنبيه أثناء قراءة الملف: {exc}"]

    return result


def load_workspace_vault(workspace_id: str | None = None, max_manifests: int = 8) -> dict[str, Any]:
    """Load isolated files and extracted data manifests for a specific Company Workspace."""
    client, bucket_name = get_primary_s3_client()
    if client is None or bucket_name is None:
        return {"configured": False, "files": [], "manifests": []}

    prefix = f"workspaces/{sanitize_workspace_id(workspace_id)}/" if workspace_id else ""
    try:
        resp = client.list_objects_v2(Bucket=bucket_name, Prefix=prefix, MaxKeys=100)
        contents = resp.get("Contents", [])
        contents.sort(key=lambda item: item["LastModified"], reverse=True)

        files_list = [
            {
                "key": item["Key"],
                "filename": PurePosixPath(item["Key"]).name,
                "size_bytes": item["Size"],
                "last_modified": item["LastModified"].isoformat(),
            }
            for item in contents
            if "/manifests/" not in item["Key"]
        ][:40]

        manifest_keys = [
            item["Key"]
            for item in contents
            if "/manifests/" in item["Key"] and item["Key"].endswith(".json")
        ][:max_manifests]

        manifests: list[dict[str, Any]] = []
        for m_key in manifest_keys:
            try:
                obj = client.get_object(Bucket=bucket_name, Key=m_key)
                body = json.loads(obj["Body"].read().decode("utf-8", errors="replace"))
                manifests.append(body)
            except Exception:
                continue

        return {
            "configured": True,
            "workspace_id": workspace_id or "all",
            "files": files_list,
            "manifests": manifests,
        }
    except Exception as exc:
        return {"configured": True, "error": str(exc), "files": [], "manifests": []}
