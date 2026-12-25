"""Passwords, signed tokens (JWT) and encryption of stored secrets."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from cryptography.fernet import Fernet
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"
ACCESS_TOKEN = "access"

password_hasher = PasswordHash.recommended()  # Argon2


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_token(user_id: uuid.UUID, purpose: str, expires_in: timedelta) -> str:
    """A signed token that says "this is user X, for <purpose>", valid until it expires."""
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "purpose": purpose, "iat": now, "exp": now + expires_in}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def read_token(token: str, purpose: str) -> uuid.UUID | None:
    """The user id in a valid, unexpired token made for `purpose`; otherwise None."""
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
        if payload.get("purpose") != purpose:
            return None
        return uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None


def create_access_token(user_id: uuid.UUID) -> str:
    return create_token(user_id, ACCESS_TOKEN, timedelta(minutes=settings.access_token_expire_minutes))


def _fernet() -> Fernet:
    if not settings.token_encryption_key:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is not set in backend/.env")
    return Fernet(settings.token_encryption_key)


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()
