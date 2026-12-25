import uuid
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from cryptography.fernet import Fernet

from app.core.config import settings
from app.models import GoogleCredential
from app.services import google_oauth

FAKE_ID_TOKEN = jwt.encode({"email": "me@gmail.com"}, "signing-key-not-checked-in-this-test", algorithm="HS256")
FAKE_TOKENS = {
    "access_token": "access-123",
    "refresh_token": "refresh-456",
    "expires_in": 3600,
    "scope": "openid email https://www.googleapis.com/auth/gmail.send",
    "id_token": FAKE_ID_TOKEN,
}


@pytest.fixture
def google_configured(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "test-client-id")
    monkeypatch.setattr(settings, "google_client_secret", "test-client-secret")
    monkeypatch.setattr(settings, "token_encryption_key", Fernet.generate_key().decode())
    monkeypatch.setattr(google_oauth, "exchange_code", lambda code: FAKE_TOKENS)


def connect(client, headers):
    url = client.get("/api/google/connect", headers=headers).json()["authorization_url"]
    state = parse_qs(urlparse(url).query)["state"][0]
    return client.get(f"/api/google/callback?code=one-time-code&state={state}", follow_redirects=False)


def test_status_and_connect_when_google_is_not_set_up(client, auth, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", None)
    status = client.get("/api/google/status", headers=auth).json()
    assert (status["configured"], status["connected"]) == (False, False)
    response = client.get("/api/google/connect", headers=auth)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "google_not_configured"


def test_the_consent_url_asks_for_offline_access(client, auth, google_configured):
    url = client.get("/api/google/connect", headers=auth).json()["authorization_url"]
    query = parse_qs(urlparse(url).query)
    assert url.startswith(google_oauth.AUTHORIZE_URL)
    assert query["client_id"] == ["test-client-id"]
    assert query["access_type"] == ["offline"]
    assert "https://www.googleapis.com/auth/gmail.send" in query["scope"][0].split()


def test_connecting_stores_the_tokens_encrypted(client, auth, google_configured, session_factory):
    response = connect(client, auth)
    assert response.status_code == 303
    assert response.headers["location"] == f"{settings.frontend_url}/settings?google=connected"

    status = client.get("/api/google/status", headers=auth).json()
    assert (status["connected"], status["google_email"]) == (True, "me@gmail.com")

    user_id = uuid.UUID(client.get("/api/auth/me", headers=auth).json()["id"])
    with session_factory() as db:
        assert "access-123" not in db.get(GoogleCredential, user_id).encrypted_access_token
        tokens = google_oauth.get_google_tokens(db, user_id)
    assert (tokens.access_token, tokens.refresh_token) == ("access-123", "refresh-456")


def test_the_callback_rejects_a_forged_state(client, google_configured):
    response = client.get("/api/google/callback?code=one-time-code&state=forged", follow_redirects=False)
    assert response.headers["location"].endswith("?google=error")


def test_the_callback_when_the_user_denies_access(client, google_configured):
    response = client.get("/api/google/callback?error=access_denied", follow_redirects=False)
    assert response.headers["location"].endswith("?google=denied")


def test_disconnecting_revokes_and_deletes_the_tokens(client, auth, google_configured, monkeypatch):
    revoked = []
    monkeypatch.setattr(google_oauth, "revoke_token", revoked.append)
    connect(client, auth)

    assert client.delete("/api/google/connection", headers=auth).status_code == 204
    assert client.get("/api/google/status", headers=auth).json()["connected"] is False
    assert revoked == ["refresh-456"]
