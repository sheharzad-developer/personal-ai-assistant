from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.schemas.user import UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me")
def update_me(payload: UserUpdate, user: CurrentUser, db: SessionDep) -> UserOut:
    """Change your name, time zone or memory setting."""
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    db.commit()
    return UserOut.model_validate(user)
