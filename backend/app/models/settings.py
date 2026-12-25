import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.common import Timestamps


class UserSettings(Timestamps, Base):
    """Application preferences, one row per user (created on first use)."""

    __tablename__ = "user_settings"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    theme: Mapped[str] = mapped_column(String(10), default="system")  # system, light or dark
    default_task_priority: Mapped[str] = mapped_column(String(10), default="medium")  # for new tasks
