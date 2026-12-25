"""Sign-out (token revocation), password changes and application settings."""

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import TokenClaims, hash_password, session_version, verify_password
from app.models import RevokedToken, User, UserSettings
from app.models.common import utcnow


def is_token_valid(db: Session, user: User, claims: TokenClaims) -> bool:
    """False if the token was signed out, or issued before the last password change."""
    if claims.session_version != session_version(user.password_changed_at):
        return False
    return db.get(RevokedToken, claims.token_id) is None


def revoke_token(db: Session, user: User, claims: TokenClaims) -> None:
    # Tidy up: revoked tokens that have expired anyway are no longer needed.
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < utcnow()))
    if db.get(RevokedToken, claims.token_id) is None:
        db.add(RevokedToken(token_id=claims.token_id, user_id=user.id, expires_at=claims.expires_at))
    db.commit()


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    """Every sign-in token issued before now stops working, on all devices."""
    if not verify_password(current_password, user.hashed_password):
        raise ApiError(400, "wrong_password", "Your current password is incorrect.")
    user.hashed_password = hash_password(new_password)
    user.password_changed_at = utcnow()
    db.commit()


def get_settings(db: Session, user: User) -> UserSettings:
    """The user's settings, created with defaults the first time."""
    settings = db.scalar(select(UserSettings).where(UserSettings.user_id == user.id))
    if settings is None:
        settings = UserSettings(user_id=user.id, theme="system", default_task_priority="medium")
        db.add(settings)
        try:
            db.commit()
        except IntegrityError:  # created by a parallel request a moment ago
            db.rollback()
            settings = db.scalars(select(UserSettings).where(UserSettings.user_id == user.id)).one()
    return settings
