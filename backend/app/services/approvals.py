"""Approve or decline an action the agent proposed. Each action is decided exactly once."""

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.interface import ActionDecision, ActionOutcome, Agent
from app.core.errors import ApiError
from app.models import Conversation, Message, PendingAction, User
from app.models.common import utcnow
from app.services.chat import user_context

logger = logging.getLogger(__name__)


def decide(
    db: Session, user: User, agent: Agent, action_id: uuid.UUID, approved: bool
) -> tuple[PendingAction, Message]:
    """Returns the updated action and the assistant message reporting the outcome."""
    # Lock the row, so a double click or a second tab can't run the same action twice.
    action = db.scalar(
        select(PendingAction)
        .where(PendingAction.id == action_id, PendingAction.user_id == user.id)
        .with_for_update()
    )
    if action is None:
        raise ApiError(404, "action_not_found", "This action doesn't exist.")
    if action.status != "pending":
        raise ApiError(409, "action_already_decided", f"This action was already handled ({action.status}).")

    decision = ActionDecision(
        action_id=action.id,
        conversation_id=action.conversation_id,
        user=user_context(user),
        type=action.type,
        details=action.details,
        approved=approved,
    )
    try:
        outcome = agent.resume(decision)
    except Exception:
        logger.exception("The agent failed to carry out action %s", action.id)
        outcome = ActionOutcome(
            status="failed",
            message="Something went wrong while carrying out this action. Please check before trying again.",
        )

    # A declined action is never recorded as executed, whatever the agent returns.
    status = outcome.status if approved else "declined"
    now = utcnow()
    action.status = status
    action.outcome_message = outcome.message
    action.result = outcome.result
    action.decided_at = now

    message = Message(
        conversation_id=action.conversation_id,
        role="assistant",
        content=outcome.message,
        status=status,
        created_at=now,
    )
    db.add(message)
    conversation = db.get(Conversation, action.conversation_id)
    if conversation is not None:
        conversation.updated_at = now
    db.commit()
    return action, message
