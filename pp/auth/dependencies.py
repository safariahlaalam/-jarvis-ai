
"""Authentication and permission dependencies for LOGOS."""

from fastapi import Cookie, Depends, HTTPException, status

from app.auth.sessions import validate_session


SESSION_COOKIE_NAME = "logos_session"


def get_current_user(
    session_token: str | None = Cookie(
        default=None,
        alias=SESSION_COOKIE_NAME,
    ),
) -> dict:
    """Require a valid authenticated session."""

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    user = validate_session(session_token)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
        )

    return user


def require_permission(permission: str):
    """Create a dependency that requires a specific permission."""

    def permission_checker(
        user: dict = Depends(get_current_user),
    ) -> dict:
        if permission not in user.get("permissions", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )

        return user

    return permission_checker


def require_owner(
    user: dict = Depends(get_current_user),
) -> dict:
    """Require the owner role."""

    if "owner" not in user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner privileges required.",
        )

    return user
