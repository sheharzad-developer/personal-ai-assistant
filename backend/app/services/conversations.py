"""Conversations belong to one user; every lookup checks ownership."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ApiError
from app.models import Conversation, Message, User

TITLE_LENGTH = 60
DEFAULT_TITLE = "New conversation"


def get_conversation(db: Session, user: User, conversation_id: uuid.UUID, *, lock: bool = False) -> Conversation:
    """The user's conversation with its messages, or a 404 error.

    Another user's conversation also gives 404, so ids can't be probed.
    """
    query = select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    if lock:
        query = query.with_for_update()
    else:
        query = query.options(selectinload(Conversation.messages).selectinload(Message.approval))
    conversation = db.scalar(query)
    if conversation is None:
        raise ApiError(404, "conversation_not_found", "Conversation not found.")
    return conversation


def list_conversations(db: Session, user: User) -> list[Conversation]:
    query = select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc())
    return list(db.scalars(query))


def create_conversation(db: Session, user: User, title: str | None) -> Conversation:
    conversation = Conversation(user_id=user.id, title=title or DEFAULT_TITLE, messages=[])
    db.add(conversation)
    db.commit()
    return conversation


def title_from_message(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= TITLE_LENGTH else line[: TITLE_LENGTH - 1].rstrip() + "…"
