from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.common import Timestamps, UUIDPrimaryKey


class User(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)  # stored lower-case
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")  # IANA name, e.g. Asia/Karachi
    # Whether the assistant may save memories about this user and use them.
    memory_enabled: Mapped[bool] = mapped_column(default=True)
    # Set when the password changes: sign-in tokens issued before this stop working.
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
