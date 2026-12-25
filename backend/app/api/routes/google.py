import logging

import httpx
from fastapi import APIRouter, Response
from fastapi.responses import RedirectResponse

from app.api.deps import CurrentUser, SessionDep
from app.core.config import settings
from app.core.errors import ApiError
from app.models import GoogleCredential, User
from app.schemas.google import GoogleConnectResponse, GoogleStatus
from app.services import google_oauth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/google", tags=["google"])


@router.get("/status")
def google_status(user: CurrentUser, db: SessionDep) -> GoogleStatus:
    credential = db.get(GoogleCredential, user.id)
    if credential is None:
        return GoogleStatus(configured=settings.google_configured, connected=False)
    return GoogleStatus(
        configured=settings.google_configured,
        connected=True,
        google_email=credential.google_email,
        scopes=credential.scopes.split(),
        connected_at=credential.updated_at,
    )


@router.get("/connect")
def connect_google(user: CurrentUser) -> GoogleConnectResponse:
    """Returns Google's consent page; send the browser there."""
    if not settings.google_configured:
        raise ApiError(503, "google_not_configured", "Google connection isn't set up on the server yet.")
    return GoogleConnectResponse(authorization_url=google_oauth.authorization_url(user.id))


@router.get("/callback", include_in_schema=False)
def google_callback(
    db: SessionDep, code: str | None = None, state: str | None = None, error: str | None = None
) -> RedirectResponse:
    """Google sends the browser here after the user allows (or denies) access."""

    def back_to_settings(result: str) -> RedirectResponse:
        return RedirectResponse(f"{settings.frontend_url}/settings?google={result}", status_code=303)

    if error:
        return back_to_settings("denied")
    user_id = google_oauth.user_id_from_state(state) if state else None
    if not code or user_id is None or db.get(User, user_id) is None or not settings.google_configured:
        return back_to_settings("error")
    try:
        google_oauth.save_tokens(db, user_id, google_oauth.exchange_code(code))
    except (httpx.HTTPError, KeyError, ValueError):
        logger.exception("Connecting a Google account failed")
        return back_to_settings("error")
    return back_to_settings("connected")


@router.delete("/connection", status_code=204)
def disconnect_google(user: CurrentUser, db: SessionDep) -> Response:
    google_oauth.disconnect(db, user.id)
    return Response(status_code=204)
