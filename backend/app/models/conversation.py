import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import Timestamps, UUIDPrimaryKey, utcnow

if TYPE_CHECKING:
    from app.models.pending_action import PendingAction


class Conversation(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "conversations"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    # What the agent is doing in this conversation: idle, running, completed,
    # pending_approval or failed. GET /api/agent/status/{id} reports it.
    agent_status: Mapped[str] = mapped_column(String(30), default="idle", server_default="idle")

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.created_at",
    )


class Message(UUIDPrimaryKey, Base):
    __tablename__ = "messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # "user" or "assistant"
    content: Mapped[str] = mapped_column(Text)
    # Assistant messages only: the agent's plan and the reply status
    # (completed, pending_approval, failed; or executed/declined for an approval outcome).
    plan: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    status: Mapped[str | None] = mapped_column(String(30))
    # Set when this reply asked the user to approve an action.
    action_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("pending_actions.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
    approval: Mapped[Optional["PendingAction"]] = relationship()
