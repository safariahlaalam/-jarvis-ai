
"""Secure server-side session management for LOGOS."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.database.connection import get_db_connection


IDLE_TIMEOUT = timedelta(minutes=30)
ABSOLUTE_TIMEOUT = timedelta(days=7)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(
    user_id: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> dict:
    """Create a session and return its raw token once."""

    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    session_id = uuid4()

    now = datetime.now(timezone.utc)
    idle_expires_at = now + IDLE_TIMEOUT
    expires_at = now + ABSOLUTE_TIMEOUT

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sessions (
                    id,
                    user_id,
                    token_hash,
                    idle_expires_at,
                    expires_at,
                    user_agent,
                    ip_address
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s);
                """,
                (
                    session_id,
                    user_id,
                    token_hash,
                    idle_expires_at,
                    expires_at,
                    user_agent,
                    ip_address,
                ),
            )

    return {
        "session_id": str(session_id),
        "token": token,
        "expires_at": expires_at.isoformat(),
    }


def validate_session(token: str) -> dict | None:
    """Validate a session and extend its idle timeout."""

    if not token:
        return None

    token_hash = _hash_token(token)
    now = datetime.now(timezone.utc)

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.id,
                    s.user_id,
                    u.email,
                    u.display_name,
                    u.is_active
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = %s
                  AND s.revoked_at IS NULL
                  AND s.idle_expires_at > %s
                  AND s.expires_at > %s
                  AND u.is_active = TRUE
                FOR UPDATE OF s;
                """,
                (token_hash, now, now),
            )

            row = cur.fetchone()
            if not row:
                return None

            session_id, user_id, email, display_name, _ = row

            cur.execute(
                """
                UPDATE sessions
                SET last_seen_at = %s,
                    idle_expires_at = LEAST(%s, expires_at)
                WHERE id = %s;
                """,
                (now, now + IDLE_TIMEOUT, session_id),
            )

            cur.execute(
                """
                SELECT DISTINCT rp.permission_key
                FROM user_roles ur
                JOIN role_permissions rp
                  ON rp.role_key = ur.role_key
                WHERE ur.user_id = %s;
                """,
                (user_id,),
            )
            permissions = [item[0] for item in cur.fetchall()]

            cur.execute(
                """
                SELECT role_key
                FROM user_roles
                WHERE user_id = %s;
                """,
                (user_id,),
            )
            roles = [item[0] for item in cur.fetchall()]

    return {
        "session_id": str(session_id),
        "user_id": str(user_id),
        "email": email,
        "display_name": display_name,
        "roles": roles,
        "permissions": permissions,
    }


def revoke_session(token: str) -> bool:
    """Revoke one session using its raw token."""

    if not token:
        return False

    token_hash = _hash_token(token)

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE sessions
                SET revoked_at = NOW()
                WHERE token_hash = %s
                  AND revoked_at IS NULL;
                """,
                (token_hash,),
            )
            return cur.rowcount == 1


def revoke_all_user_sessions(user_id: str) -> int:
    """Revoke all active sessions belonging to one user."""

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE sessions
                SET revoked_at = NOW()
                WHERE user_id = %s
                  AND revoked_at IS NULL;
                """,
                (user_id,),
            )
            return cur.rowcount
