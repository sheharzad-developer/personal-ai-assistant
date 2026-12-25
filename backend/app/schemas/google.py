from datetime import datetime

from pydantic import BaseModel, Field


class GoogleStatus(BaseModel):
    configured: bool  # the server has Google OAuth credentials
    connected: bool
    google_email: str | None = None
    scopes: list[str] = Field(default_factory=list)
    connected_at: datetime | None = None


class GoogleConnectResponse(BaseModel):
    authorization_url: str  # send the browser here
