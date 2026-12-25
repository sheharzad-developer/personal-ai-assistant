"""Shared FastAPI dependencies: add one of these as a parameter type in an endpoint."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.agent import get_agent
from app.agent.interface import Agent
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import ACCESS_TOKEN, read_token
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

SessionDep = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    """The signed-in user, from the `Authorization: Bearer <token>` header."""
    if credentials is None:
        raise ApiError(401, "not_authenticated", "Please sign in.", headers={"WWW-Authenticate": "Bearer"})
    user_id = read_token(credentials.credentials, ACCESS_TOKEN)
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise ApiError(
            401, "invalid_token", "Your session has expired. Please sign in again.", headers={"WWW-Authenticate": "Bearer"}
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AgentDep = Annotated[Agent, Depends(get_agent)]
