"""PostgreSQL connection and persistent Company Workspace schema management."""
from contextlib import contextmanager
import json
import os
from typing import Any, Iterator
import uuid

import psycopg


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip()


@contextmanager
def get_db_connection() -> Iterator[psycopg.Connection]:
    db_url = get_database_url()
    if not db_url:
        raise RuntimeError("DATABASE_URL is not configured.")
    with psycopg.connect(db_url, connect_timeout=6) as conn:
        yield conn


def database_component_status() -> dict[str, Any]:
    """Return PostgreSQL connectivity status for /api/health."""
    if not get_database_url():
        return {"status": "unconfigured", "ok": False}
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        return {"status": "ok", "ok": True}
    except Exception as exc:
        return {"status": "error", "ok": False, "detail": str(exc)}


def ensure_workspace_schema() -> bool:
    """Idempotently create or upgrade tables for Company Workspaces, Auto-Reports, and Memory."""
    if not get_database_url():
        return False

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    industry TEXT DEFAULT 'general',
                    location TEXT DEFAULT 'العراق',
                    currency TEXT DEFAULT 'IQD',
                    status TEXT DEFAULT 'active',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
                """
            )
            for alter_stmt in (
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS description TEXT DEFAULT '';",
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS industry TEXT DEFAULT 'general';",
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS location TEXT DEFAULT 'العراق';",
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS currency TEXT DEFAULT 'IQD';",
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active';",
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();",
                "ALTER TABLE projects ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();",
            ):
                try:
                    cur.execute(alter_stmt)
                except Exception:
                    conn.rollback()

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace_reports (
                    id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    trigger_source TEXT NOT NULL DEFAULT 'file_upload',
                    source_filename TEXT DEFAULT '',
                    report_title TEXT NOT NULL,
                    executive_report TEXT NOT NULL,
                    clarifying_questions JSONB DEFAULT '[]'::jsonb,
                    computed_metrics JSONB DEFAULT '{}'::jsonb,
                    data_quality_status TEXT DEFAULT 'valid',
                    agents_used JSONB DEFAULT '[]'::jsonb,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
                """
            )
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_workspace_reports_ws
                ON workspace_reports (workspace_id, created_at DESC);
                """
            )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace_messages (
                    id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata JSONB DEFAULT '{}'::jsonb,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
                """
            )
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_workspace_messages_ws
                ON workspace_messages (workspace_id, created_at ASC);
                """
            )
        conn.commit()
    return True


def list_all_workspaces() -> list[dict[str, Any]]:
    if not get_database_url():
        return []
    ensure_workspace_schema()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    p.*,
                    (SELECT COUNT(*) FROM workspace_reports r WHERE r.workspace_id = p.id::text) AS reports_count,
                    (SELECT COUNT(*) FROM workspace_messages m WHERE m.workspace_id = p.id::text) AS messages_count
                FROM projects p
                ORDER BY p.created_at DESC NULLS LAST
                LIMIT 100;
                """
            )
            rows = cur.fetchall()
            cols = [d[0] for d in (cur.description or [])]
            return [dict(zip(cols, r)) for r in rows]


def get_workspace_by_id(workspace_id: str) -> dict[str, Any] | None:
    if not get_database_url() or not workspace_id:
        return None
    ensure_workspace_schema()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM projects WHERE id::text = %s LIMIT 1;",
                (workspace_id,),
            )
            row = cur.fetchone()
            cols = [d[0] for d in (cur.description or [])]
            return dict(zip(cols, row)) if row else None


def create_workspace_record(
    name: str,
    description: str = "",
    industry: str = "general",
    location: str = "العراق",
    currency: str = "IQD",
    status: str = "active",
) -> dict[str, Any]:
    ensure_workspace_schema()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name, column_default, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'projects';
                """
            )
            col_info = {r[0]: {"default": r[1], "type": r[2]} for r in cur.fetchall()}

            row_data: dict[str, Any] = {}
            if "id" in col_info and col_info["id"]["default"] is None:
                row_data["id"] = str(uuid.uuid4())

            if "name" in col_info:
                row_data["name"] = name.strip()
            elif "title" in col_info:
                row_data["title"] = name.strip()

            for desc_col in ("description", "details", "summary"):
                if desc_col in col_info:
                    row_data[desc_col] = description.strip()
                    break

            if "industry" in col_info:
                row_data["industry"] = industry.strip() or "general"
            if "location" in col_info:
                row_data["location"] = location.strip() or "العراق"
            if "currency" in col_info:
                row_data["currency"] = currency.strip() or "IQD"
            if "status" in col_info:
                row_data["status"] = status.strip() or "active"

            cols_sql = ", ".join(row_data.keys())
            placeholders = ", ".join(["%s"] * len(row_data))
            cur.execute(
                f"INSERT INTO projects ({cols_sql}) VALUES ({placeholders}) RETURNING *;",
                list(row_data.values()),
            )
            inserted = cur.fetchone()
            ret_cols = [d[0] for d in (cur.description or [])]
        conn.commit()
    return dict(zip(ret_cols, inserted)) if inserted else row_data


def delete_workspace_record(workspace_id: str) -> bool:
    if not get_database_url() or not workspace_id:
        return False
    ensure_workspace_schema()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM workspace_messages WHERE workspace_id = %s;", (workspace_id,))
            cur.execute("DELETE FROM workspace_reports WHERE workspace_id = %s;", (workspace_id,))
            cur.execute("DELETE FROM projects WHERE id::text = %s;", (workspace_id,))
            deleted = cur.rowcount > 0
        conn.commit()
    return deleted


def save_workspace_report(
    workspace_id: str,
    report_title: str,
    executive_report: str,
    clarifying_questions: list[str],
    computed_metrics: dict[str, Any],
    data_quality_status: str = "valid",
    agents_used: list[str] | None = None,
    trigger_source: str = "file_upload",
    source_filename: str = "",
) -> dict[str, Any] | None:
    if not get_database_url() or not workspace_id:
        return None
    ensure_workspace_schema()
    report_id = str(uuid.uuid4())
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workspace_reports (
                    id, workspace_id, trigger_source, source_filename,
                    report_title, executive_report, clarifying_questions,
                    computed_metrics, data_quality_status, agents_used
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s::jsonb)
                RETURNING id, workspace_id, trigger_source, source_filename,
                          report_title, executive_report, clarifying_questions,
                          computed_metrics, data_quality_status, agents_used, created_at;
                """,
                (
                    report_id,
                    workspace_id,
                    trigger_source,
                    source_filename,
                    report_title,
                    executive_report,
                    json.dumps(clarifying_questions, ensure_ascii=False),
                    json.dumps(computed_metrics, ensure_ascii=False),
                    data_quality_status,
                    json.dumps(agents_used or [], ensure_ascii=False),
                ),
            )
            row = cur.fetchone()
            cols = [d[0] for d in (cur.description or [])]
        conn.commit()
    return dict(zip(cols, row)) if row else None


def fetch_workspace_history(workspace_id: str, limit: int = 12) -> dict[str, Any]:
    if not get_database_url() or not workspace_id:
        return {"workspace": None, "reports": [], "messages": []}

    ensure_workspace_schema()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM projects WHERE id::text = %s LIMIT 1;",
                (workspace_id,),
            )
            ws_row = cur.fetchone()
            ws_cols = [d[0] for d in (cur.description or [])]
            workspace = dict(zip(ws_cols, ws_row)) if ws_row else None

            cur.execute(
                """
                SELECT id, trigger_source, source_filename, report_title,
                       executive_report, clarifying_questions, computed_metrics,
                       data_quality_status, agents_used, created_at
                FROM workspace_reports
                WHERE workspace_id = %s
                ORDER BY created_at DESC
                LIMIT %s;
                """,
                (workspace_id, limit),
            )
            rep_rows = cur.fetchall()
            rep_cols = [d[0] for d in (cur.description or [])]
            reports = [dict(zip(rep_cols, r)) for r in rep_rows]

            cur.execute(
                """
                SELECT id, role, content, metadata, created_at
                FROM workspace_messages
                WHERE workspace_id = %s
                ORDER BY created_at DESC
                LIMIT 24;
                """,
                (workspace_id,),
            )
            msg_rows = cur.fetchall()
            messages = [
                {
                    "id": r[0],
                    "role": r[1],
                    "content": r[2],
                    "metadata": r[3] or {},
                    "created_at": str(r[4]),
                }
                for r in reversed(msg_rows)
            ]

    return {"workspace": workspace, "reports": reports, "messages": messages}


def append_workspace_message(
    workspace_id: str,
    role: str,
    content: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    if not get_database_url() or not workspace_id:
        return
    ensure_workspace_schema()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workspace_messages (id, workspace_id, role, content, metadata)
                VALUES (%s, %s, %s, %s, %s::jsonb);
                """,
                (
                    str(uuid.uuid4()),
                    workspace_id,
                    role,
                    content,
                    json.dumps(metadata or {}, ensure_ascii=False),
                ),
            )
        conn.commit()
