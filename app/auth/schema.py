
"""PostgreSQL schema for LOGOS multi-user authentication."""

from app.database.connection import get_database_url, get_db_connection


ROLES = {
    "owner": "System owner",
    "admin": "Administrator",
    "member": "Standard user",
    "read_only": "Read-only user",
}

PERMISSIONS = {
    "users.read",
    "users.create",
    "users.update",
    "users.disable",
    "roles.manage",
    "sessions.read",
    "sessions.revoke",
    "projects.read",
    "projects.create",
    "projects.update",
    "projects.delete",
    "files.read",
    "files.upload",
    "files.delete",
    "chat.use",
    "reports.read",
    "reports.create",
}

ROLE_PERMISSIONS = {
    "owner": PERMISSIONS,
    "admin": PERMISSIONS - {"roles.manage"},
    "member": {
        "projects.read",
        "projects.create",
        "projects.update",
        "files.read",
        "files.upload",
        "chat.use",
        "reports.read",
        "reports.create",
    },
    "read_only": {
        "projects.read",
        "files.read",
        "reports.read",
    },
}


def ensure_auth_schema() -> bool:
    """Create authentication tables and seed default roles and permissions."""

    if not get_database_url():
        return False

    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id UUID PRIMARY KEY,
            email TEXT NOT NULL,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            last_login_at TIMESTAMPTZ
        );
        """,
        """
        CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_unique
        ON users (LOWER(email));
        """,
        """
        CREATE TABLE IF NOT EXISTS roles (
            role_key TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS permissions (
            permission_key TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS user_roles (
            user_id UUID NOT NULL
                REFERENCES users(id) ON DELETE CASCADE,
            role_key TEXT NOT NULL
                REFERENCES roles(role_key),
            assigned_by UUID REFERENCES users(id),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY (user_id, role_key)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS role_permissions (
            role_key TEXT NOT NULL
                REFERENCES roles(role_key) ON DELETE CASCADE,
            permission_key TEXT NOT NULL
                REFERENCES permissions(permission_key) ON DELETE CASCADE,
            PRIMARY KEY (role_key, permission_key)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL
                REFERENCES users(id) ON DELETE CASCADE,
            token_hash CHAR(64) NOT NULL UNIQUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            idle_expires_at TIMESTAMPTZ NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            revoked_at TIMESTAMPTZ,
            user_agent TEXT,
            ip_address INET,
            CHECK (expires_at > created_at),
            CHECK (idle_expires_at <= expires_at)
        );
        """,
        """
        CREATE INDEX IF NOT EXISTS sessions_user_id_idx
        ON sessions (user_id);
        """,
        """
        CREATE INDEX IF NOT EXISTS sessions_expiry_idx
        ON sessions (expires_at);
        """,
        """
        CREATE TABLE IF NOT EXISTS auth_audit_logs (
            id UUID PRIMARY KEY,
            user_id UUID REFERENCES users(id) ON DELETE SET NULL,
            event_key TEXT NOT NULL,
            ip_address INET,
            user_agent TEXT,
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """,
    ]

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for statement in statements:
                cur.execute(statement)

            cur.executemany(
                """
                INSERT INTO roles (role_key, description)
                VALUES (%s, %s)
                ON CONFLICT (role_key)
                DO UPDATE SET description = EXCLUDED.description;
                """,
                list(ROLES.items()),
            )

            cur.executemany(
                """
                INSERT INTO permissions (permission_key, description)
                VALUES (%s, %s)
                ON CONFLICT (permission_key)
                DO UPDATE SET description = EXCLUDED.description;
                """,
                [
                    (key, key.replace(".", " ").title())
                    for key in sorted(PERMISSIONS)
                ],
            )

            for role, permissions in ROLE_PERMISSIONS.items():
                cur.executemany(
                    """
                    INSERT INTO role_permissions (
                        role_key,
                        permission_key
                    )
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING;
                    """,
                    [(role, permission) for permission in sorted(permissions)],
                )

    return True
