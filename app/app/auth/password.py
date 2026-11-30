
"""Argon2id password hashing utilities for LOGOS."""
from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a password using the recommended Argon2id configuration."""
    if not password or len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its stored hash."""
    if not password or not password_hash:
        return False

    try:
        return _password_hash.verify(password, password_hash)
    except (ValueError, TypeError):
        return False
