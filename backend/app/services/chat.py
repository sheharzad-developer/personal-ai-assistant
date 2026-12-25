"""Chat: save the user's message, ask the agent, store its reply and any proposed action."""

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agent.interface import Agent, AgentReply, AgentRequest, HistoryMessage, UserContext
from app.core.errors import ApiError
from app.models import Conversation, Memory, Message, PendingAction, User
from app.models.common import utcnow

logger = logging.getLogger(__name__)

TITLE_LENGTH = 60


def user_context(user: User) -> UserContext:
    return UserContext(
        user_id=user.id,
        full_name=user.full_name,
        timezone=user.timezone,
        memory_enabled=user.memory_enabled,
    )


def get_conversation(db: Session, user: User, conversation_id: uuid.UUID) -> Conversation:
    """The user's conversation with its messages, or a 404 error."""
    conversation = db.scalar(
        select(Conversation)
        .where(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .options(selectinload(Conversation.messages).selectinload(Message.action))
    )
    if conversation is None:
        raise ApiError(404, "conversation_not_found", "Conversation not found.")
    return conversation


def send_message(
    db: Session, user: User, agent: Agent, text: str, conversation_id: uuid.UUID | None
) -> tuple[Conversation, Message, Message]:
    """Returns the conversation, the saved user message and the assistant's reply."""
    if conversation_id is None:
        conversation = Conversation(user_id=user.id, title=_make_title(text))
        db.add(conversation)
        db.flush()  # gives the new conversation its id
    else:
        conversation = get_conversation(db, user, conversation_id)

    history = [HistoryMessage(role=m.role, content=m.content) for m in conversation.messages]
    user_message = Message(role="user", content=text, created_at=utcnow())
    conversation.messages.append(user_message)

    memories: list[str] = []
    if user.memory_enabled:
        memories = list(db.scalars(select(Memory.content).where(Memory.user_id == user.id).order_by(Memory.created_at)))

    request = AgentRequest(
        user=user_context(user),
        conversation_id=conversation.id,
        message=text,
        history=history,
        memories=memories,
    )
    try:
        reply = agent.run(request)
    except Exception:
        logger.exception("The agent failed to handle a message")
        reply = AgentReply(message="Sorry, something went wrong while handling that. Please try again.", status="failed")

    action = None
    if reply.proposed_action is not None:
        action = PendingAction(
            user_id=user.id,
            conversation_id=conversation.id,
            type=reply.proposed_action.type,
            summary=reply.proposed_action.summary[:300],
            details=reply.proposed_action.details,
        )
        db.add(action)

    if action is not None:
        status = "awaiting_approval"
    else:
        status = "failed" if reply.status == "failed" else "completed"
    assistant_message = Message(
        role="assistant",
        content=reply.message,
        plan=[step.model_dump() for step in reply.plan] or None,
        status=status,
        action=action,
        created_at=utcnow(),
    )
    conversation.messages.append(assistant_message)

    if user.memory_enabled:
        for fact in reply.new_memories:
            if fact.strip():
                db.add(Memory(user_id=user.id, content=fact.strip()))

    conversation.updated_at = utcnow()
    db.commit()
    return conversation, user_message, assistant_message


def _make_title(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= TITLE_LENGTH else line[: TITLE_LENGTH - 1].rstrip() + "…"
