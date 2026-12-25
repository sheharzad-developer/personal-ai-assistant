"""Talking to the agent: save the user's message, call the agent, store its reply and any pending approval."""

import logging
import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.interface import Agent, AgentReply, AgentRequest, HistoryMessage, UserContext
from app.core.errors import ApiError
from app.models import Conversation, Memory, Message, PendingAction, User
from app.models.common import utcnow
from app.services.conversations import DEFAULT_TITLE, get_conversation, title_from_message

logger = logging.getLogger(__name__)

# A conversation marked "running" for longer than this is treated as stuck (e.g. the server restarted).
RUNNING_TIMEOUT = timedelta(minutes=5)


@dataclass
class ChatResult:
    conversation: Conversation
    user_message: Message
    assistant_message: Message
    approval: PendingAction | None


def user_context(user: User) -> UserContext:
    return UserContext(
        user_id=user.id,
        full_name=user.full_name,
        timezone=user.timezone,
        memory_enabled=user.memory_enabled,
    )


def send_message(db: Session, user: User, agent: Agent, text: str, conversation_id: uuid.UUID | None) -> ChatResult:
    # 1. Save the user's message and mark the conversation as running, so the status
    #    endpoint can report it and a second message can't start while this one runs.
    if conversation_id is None:
        conversation = Conversation(user_id=user.id, title=title_from_message(text), messages=[])
        db.add(conversation)
        db.flush()  # gives the new conversation its id
    else:
        conversation = get_conversation(db, user, conversation_id, lock=True)
        if conversation.agent_status == "running" and conversation.updated_at > utcnow() - RUNNING_TIMEOUT:
            raise ApiError(409, "agent_busy", "The assistant is still working on your previous message.")
        if conversation.title == DEFAULT_TITLE and not conversation.messages:
            conversation.title = title_from_message(text)

    history = [HistoryMessage(role=m.role, content=m.content) for m in conversation.messages]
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

    user_message = Message(role="user", content=text, created_at=utcnow())
    conversation.messages.append(user_message)
    conversation.agent_status = "running"
    conversation.updated_at = utcnow()
    db.commit()

    # 2. Ask the agent. It may take a while; no database lock is held meanwhile.
    try:
        reply = agent.run(request)
    except Exception:
        logger.exception("The agent failed to handle a message in conversation %s", conversation.id)
        reply = AgentReply(message="Sorry, something went wrong while handling that. Please try again.", status="failed")

    # 3. Store the reply. Whether an approval is needed is decided by what the agent
    #    proposed, not only by the status it reports.
    approval = None
    if reply.pending_approval is not None:
        approval = PendingAction(
            user_id=user.id,
            conversation_id=conversation.id,
            action_type=reply.pending_approval.action_type,
            description=reply.pending_approval.description[:300],
            details=reply.pending_approval.details,
        )
        db.add(approval)
        status = "pending_approval"
    elif reply.status == "pending_approval":
        logger.warning("Agent reported pending_approval without an action (conversation %s)", conversation.id)
        status = "failed"
    else:
        status = reply.status

    assistant_message = Message(
        role="assistant",
        content=reply.message,
        plan=[step.model_dump() for step in reply.plan] or None,
        status=status,
        approval=approval,
        created_at=utcnow(),
    )
    conversation.messages.append(assistant_message)

    if user.memory_enabled:
        for fact in reply.new_memories:
            if fact.strip():
                db.add(Memory(user_id=user.id, content=fact.strip()[:2000]))

    conversation.agent_status = status
    conversation.updated_at = utcnow()
    db.commit()
    return ChatResult(conversation, user_message, assistant_message, approval)


def pending_approvals(db: Session, conversation_id: uuid.UUID) -> list[PendingAction]:
    query = (
        select(PendingAction)
        .where(PendingAction.conversation_id == conversation_id, PendingAction.status == "pending")
        .order_by(PendingAction.created_at)
    )
    return list(db.scalars(query))
