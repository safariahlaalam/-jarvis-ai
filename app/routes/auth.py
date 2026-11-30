
"""Authentication API routes for LOGOS."""

from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from pydantic import BaseModel, Field

from app.auth.dependencies import SESSION_COOKIE_NAME, get_current_user
from app.auth.password import verify_password
from app.auth.sessions import create_session, revoke_session
from app.database.connection import get_db_connection


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response):
    email = payload.email.strip().lower()

    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid email address.",
        )

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, email, display_name, password_hash, is_active
                FROM users
                WHERE LOWER(email) = %s
                LIMIT 1;
                """,
                (email,),
            )
            user = cur.fetchone()

    if not user or not user[4] or not verify_password(payload.password, user[3]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    session = create_session(
        user_id=str(user[0]),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session["token"],
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/",
    )

    return {
        "authenticated": True,
        "user": {
            "id": str(user[0]),
            "email": user[1],
            "display_name": user[2],
        },
        "expires_at": session["expires_at"],
    }


@router.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(
        default=None,
        alias=SESSION_COOKIE_NAME,
    ),
):
    if session_token:
        revoke_session(session_token)

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        secure=True,
        httponly=True,
        samesite="lax",
    )

    return {"authenticated": False, "message": "Logged out."}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {
        "authenticated": True,
        "user": {
            "id": user["user_id"],
            "email": user["email"],
            "display_name": user["display_name"],
            "roles": user["roles"],
            "permissions": user["permissions"],
        },
    }
