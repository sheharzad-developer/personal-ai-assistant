from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.schemas.auth import TokenResponse
from app.schemas.user import PasswordChange, SettingsOut, SettingsUpdate, UserOut, UserUpdate
from app.core.security import create_access_token
from app.services import accounts

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def get_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me")
def update_me(payload: UserUpdate, user: CurrentUser, db: SessionDep) -> UserOut:
    """Change your name, time zone or memory setting."""
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    db.commit()
    return UserOut.model_validate(user)


@router.post("/me/password")
def change_password(payload: PasswordChange, user: CurrentUser, db: SessionDep) -> TokenResponse:
    """Signs out every other session. Returns a fresh token for this one."""
    accounts.change_password(db, user, payload.current_password, payload.new_password)
    return TokenResponse(access_token=create_access_token(user.id, user.password_changed_at), user=UserOut.model_validate(user))


@router.get("/me/settings")
def get_settings(user: CurrentUser, db: SessionDep) -> SettingsOut:
    return SettingsOut.model_validate(accounts.get_settings(db, user))


@router.patch("/me/settings")
def update_settings(payload: SettingsUpdate, user: CurrentUser, db: SessionDep) -> SettingsOut:
    settings = accounts.get_settings(db, user)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(settings, field, value)
    db.commit()
    return SettingsOut.model_validate(settings)
