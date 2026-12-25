"""Shared FastAPI dependencies: add one of these as a parameter type in an endpoint."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.agent import get_agent
from app.agent.interface import Agent
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import ACCESS_TOKEN, TokenClaims, read_token
from app.models import User
from app.services.accounts import is_token_valid

bearer_scheme = HTTPBearer(auto_error=False)

SessionDep = Annotated[Session, Depends(get_db)]


@dataclass
class AuthSession:
    user: User
    claims: TokenClaims


def get_auth_session(
    db: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthSession:
    """The signed-in user and their token, from the `Authorization: Bearer <token>` header."""
    if credentials is None:
        raise ApiError(401, "not_authenticated", "Please sign in.", headers={"WWW-Authenticate": "Bearer"})
    claims = read_token(credentials.credentials, ACCESS_TOKEN)
    user = db.get(User, claims.user_id) if claims else None
    if claims is None or user is None or not is_token_valid(db, user, claims):
        raise ApiError(
            401, "invalid_token", "Your session has expired. Please sign in again.", headers={"WWW-Authenticate": "Bearer"}
        )
    return AuthSession(user=user, claims=claims)


def get_current_user(session: Annotated[AuthSession, Depends(get_auth_session)]) -> User:
    return session.user


CurrentSession = Annotated[AuthSession, Depends(get_auth_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AgentDep = Annotated[Agent, Depends(get_agent)]
