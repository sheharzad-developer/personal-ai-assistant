"""Connecting a user's Google account (OAuth 2.0 authorization code flow).

The app runs this flow and stores the tokens encrypted. The agent's Gmail and
Calendar tools read them with get_google_tokens().
"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_token, decrypt, encrypt, read_token
from app.models import GoogleCredential
from app.models.common import utcnow

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
STATE_PURPOSE = "google_oauth"


@dataclass
class GoogleTokens:
    access_token: str
    refresh_token: str | None
    expires_at: datetime | None
    scopes: list[str]
    google_email: str | None


def authorization_url(user_id: uuid.UUID) -> str:
    """Google's consent page. `state` ties the callback to this user and expires in 10 minutes."""
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": " ".join(settings.google_scopes),
        "access_type": "offline",  # also return a refresh token
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": create_token(user_id, STATE_PURPOSE, timedelta(minutes=10)),
    }
    return f"{AUTHORIZE_URL}?{urlencode(params)}"


def user_id_from_state(state: str) -> uuid.UUID | None:
    claims = read_token(state, STATE_PURPOSE)
    return claims.user_id if claims else None


def exchange_code(code: str) -> dict[str, Any]:
    """Swap the one-time code from Google's redirect for tokens."""
    response = httpx.post(
        TOKEN_URL,
        data={
            "code": code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": settings.google_redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def save_tokens(db: Session, user_id: uuid.UUID, tokens: dict[str, Any]) -> GoogleCredential:
    credential = db.get(GoogleCredential, user_id) or GoogleCredential(user_id=user_id)
    if id_token := tokens.get("id_token"):
        # It came straight from Google over HTTPS, so reading it without verifying is safe here.
        credential.google_email = jwt.decode(id_token, options={"verify_signature": False}).get("email")
    credential.scopes = tokens.get("scope", "")
    credential.encrypted_access_token = encrypt(tokens["access_token"])
    if refresh_token := tokens.get("refresh_token"):
        credential.encrypted_refresh_token = encrypt(refresh_token)
    credential.expires_at = utcnow() + timedelta(seconds=int(tokens.get("expires_in", 3600)))
    db.add(credential)
    db.commit()
    return credential


def get_google_tokens(db: Session, user_id: uuid.UUID) -> GoogleTokens | None:
    """For the agent's Gmail/Calendar tools: the user's decrypted tokens, or None if not connected."""
    credential = db.get(GoogleCredential, user_id)
    if credential is None:
        return None
    return GoogleTokens(
        access_token=decrypt(credential.encrypted_access_token),
        refresh_token=decrypt(credential.encrypted_refresh_token) if credential.encrypted_refresh_token else None,
        expires_at=credential.expires_at,
        scopes=credential.scopes.split(),
        google_email=credential.google_email,
    )


def revoke_token(token: str) -> None:
    httpx.post(REVOKE_URL, data={"token": token}, timeout=10)


def disconnect(db: Session, user_id: uuid.UUID) -> None:
    credential = db.get(GoogleCredential, user_id)
    if credential is None:
        return
    try:
        revoke_token(decrypt(credential.encrypted_refresh_token or credential.encrypted_access_token))
    except Exception:
        pass  # Best effort: the stored tokens are deleted either way.
    db.delete(credential)
    db.commit()
