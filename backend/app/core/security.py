"""Passwords, signed tokens (JWT) and encryption of stored secrets."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from cryptography.fernet import Fernet
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"
ACCESS_TOKEN = "access"
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

password_hasher = PasswordHash.recommended()  # Argon2


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


@dataclass(frozen=True)
class TokenClaims:
    user_id: uuid.UUID
    token_id: str  # "jti": lets a single token be revoked on sign-out
    issued_at: datetime
    expires_at: datetime
    session_version: int  # must match the user's current version (changes with the password)


def create_token(user_id: uuid.UUID, purpose: str, expires_in: timedelta, session_version: int = 0) -> str:
    """A signed token that says "this is user X, for <purpose>", valid until it expires."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "purpose": purpose,
        "jti": uuid.uuid4().hex,
        "ver": session_version,
        "iat": now,
        "exp": now + expires_in,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def read_token(token: str, purpose: str) -> TokenClaims | None:
    """The claims of a valid, unexpired token made for `purpose`; otherwise None."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[ALGORITHM], options={"require": ["sub", "jti", "iat", "exp"]}
        )
        if payload.get("purpose") != purpose:
            return None
        return TokenClaims(
            user_id=uuid.UUID(payload["sub"]),
            token_id=str(payload["jti"]),
            issued_at=datetime.fromtimestamp(payload["iat"], UTC),
            expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            session_version=int(payload.get("ver", 0)),
        )
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        return None


def session_version(password_changed_at: datetime | None) -> int:
    """Changes whenever the password changes, which invalidates every older token."""
    if password_changed_at is None:
        return 0
    return (password_changed_at - EPOCH) // timedelta(microseconds=1)  # exact, no float rounding


def create_access_token(user_id: uuid.UUID, password_changed_at: datetime | None = None) -> str:
    return create_token(
        user_id,
        ACCESS_TOKEN,
        timedelta(minutes=settings.access_token_expire_minutes),
        session_version(password_changed_at),
    )


def _fernet() -> Fernet:
    if not settings.token_encryption_key:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is not set in backend/.env")
    return Fernet(settings.token_encryption_key)


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()
