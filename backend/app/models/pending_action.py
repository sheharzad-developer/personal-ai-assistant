import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.common import UUIDPrimaryKey, utcnow


class PendingAction(UUIDPrimaryKey, Base):
    """Something the agent wants to do that changes data, e.g. send an email.

    Nothing happens until the user decides. Status moves from "pending" to
    "executed" or "failed" (approved), or to "declined".
    """

    __tablename__ = "pending_actions"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    action_type: Mapped[str] = mapped_column(String(50))  # e.g. send_email, create_event
    description: Mapped[str] = mapped_column(String(300))  # one line for the approval card
    details: Mapped[dict[str, Any]] = mapped_column(JSONB)  # exactly what the user approves
    status: Mapped[str] = mapped_column(String(20), default="pending")
    result_message: Mapped[str | None] = mapped_column(Text)  # the user-readable outcome
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
