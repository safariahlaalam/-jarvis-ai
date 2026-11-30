
"""Account provisioning for LOGOS authentication."""

from uuid import uuid4

from app.auth.password import hash_password
from app.database.connection import get_db_connection


def bootstrap_owner(
    email: str,
    display_name: str,
    password: str,
) -> str:
    """Create the first owner account exactly once.

    Returns the new owner's UUID as a string.
    Raises RuntimeError if an owner already exists.
    """

    normalized_email = email.strip().lower()
    normalized_name = display_name.strip()

    if not normalized_email or "@" not in normalized_email:
        raise ValueError("A valid email address is required.")

    if not normalized_name:
        raise ValueError("Display name is required.")

    password_hash = hash_password(password)
    user_id = uuid4()

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # Serialize concurrent bootstrap attempts.
            cur.execute(
                "SELECT pg_advisory_xact_lock(hashtext(%s));",
                ("logos_owner_bootstrap",),
            )

            cur.execute(
                """
                SELECT 1
                FROM user_roles
                WHERE role_key = 'owner'
                LIMIT 1;
                """
            )

            if cur.fetchone():
                raise RuntimeError("An owner account already exists.")

            cur.execute(
                """
                INSERT INTO users (
                    id, email, display_name, password_hash
                )
                VALUES (%s, %s, %s, %s);
                """,
                (user_id, normalized_email, normalized_name, password_hash),
            )

            cur.execute(
                """
                INSERT INTO user_roles (user_id, role_key)
                VALUES (%s, 'owner');
                """,
                (user_id,),
            )

    return str(user_id)
