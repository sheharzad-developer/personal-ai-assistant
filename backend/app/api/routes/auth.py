from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentSession, CurrentUser, SessionDep
from app.core.config import settings
from app.core.errors import ApiError
from app.core.rate_limit import limit_by_ip
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User, UserSettings
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserOut
from app.services.accounts import revoke_token

router = APIRouter(prefix="/auth", tags=["auth"])


def _signed_in(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(user.id, user.password_changed_at), user=UserOut.model_validate(user))


@router.post(
    "/register", status_code=201, dependencies=[Depends(limit_by_ip("register", lambda: settings.register_rate_limit))]
)
def register(payload: RegisterRequest, db: SessionDep) -> TokenResponse:
    email = payload.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise ApiError(409, "email_taken", "An account with this email already exists.")
    user = User(email=email, hashed_password=hash_password(payload.password), full_name=payload.full_name)
    db.add(user)
    try:
        db.flush()
        db.add(UserSettings(user_id=user.id, theme="system", default_task_priority="medium"))
        db.commit()
    except IntegrityError:  # the same email registered a moment ago
        db.rollback()
        raise ApiError(409, "email_taken", "An account with this email already exists.")
    return _signed_in(user)


@router.post("/login", dependencies=[Depends(limit_by_ip("login", lambda: settings.login_rate_limit))])
def login(payload: LoginRequest, db: SessionDep) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise ApiError(401, "invalid_credentials", "Wrong email or password.")
    return _signed_in(user)


@router.post("/logout", status_code=204)
def logout(session: CurrentSession, db: SessionDep) -> Response:
    """End this session: the token stops working immediately, on the server too."""
    revoke_token(db, session.user, session.claims)
    return Response(status_code=204)


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
