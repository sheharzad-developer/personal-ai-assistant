"""Approve or decline an action the agent proposed. Each action is decided exactly once."""

import logging
import uuid
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.interface import ActionDecision, ActionResult, Agent
from app.core.errors import ApiError
from app.models import Conversation, Message, PendingAction, User
from app.models.common import utcnow
from app.services.agent import pending_approvals, user_context

logger = logging.getLogger(__name__)

# The agent's result status -> the stored approval status.
APPROVAL_STATUS = {"success": "executed", "failed": "failed", "declined": "declined"}


@dataclass
class DecisionResult:
    status: Literal["success", "failed", "declined"]
    approval: PendingAction
    message: Message


def get_approval(db: Session, user: User, action_id: uuid.UUID, *, lock: bool = False) -> PendingAction:
    """The user's approval, or 404 (also for another user's approval)."""
    query = select(PendingAction).where(PendingAction.id == action_id, PendingAction.user_id == user.id)
    if lock:
        query = query.with_for_update()
    approval = db.scalar(query)
    if approval is None:
        raise ApiError(404, "action_not_found", "This action doesn't exist.")
    return approval


def decide(db: Session, user: User, agent: Agent, action_id: uuid.UUID, approved: bool) -> DecisionResult:
    # Lock the row, so a double click or a second tab can't run the same action twice.
    approval = get_approval(db, user, action_id, lock=True)
    if approval.status != "pending":
        raise ApiError(409, "action_already_decided", f"This action was already handled ({approval.status}).")

    decision = ActionDecision(
        action_id=approval.id,
        decision="approved" if approved else "declined",
        conversation_id=approval.conversation_id,
        user=user_context(user),
        action_type=approval.action_type,
        details=approval.details,
    )
    try:
        result = agent.resume(decision)
    except Exception:
        logger.exception("The agent failed to carry out action %s", approval.id)
        result = ActionResult(
            status="failed",
            message="Something went wrong while carrying out this action. Please check before trying again.",
        )

    if not approved:
        status = "declined"  # never recorded as executed, whatever the agent returns
    elif result.status == "declined":
        status = "failed"  # approved but not carried out
    else:
        status = APPROVAL_STATUS[result.status]

    now = utcnow()
    approval.status = status
    approval.result_message = result.message
    approval.result = result.data
    approval.decided_at = now

    message = Message(
        conversation_id=approval.conversation_id,
        role="assistant",
        content=result.message,
        status=status,
        created_at=now,
    )
    db.add(message)
    db.flush()

    conversation = db.get(Conversation, approval.conversation_id)
    if conversation is not None:
        if pending_approvals(db, conversation.id):
            conversation.agent_status = "pending_approval"
        else:
            conversation.agent_status = "failed" if status == "failed" else "completed"
        conversation.updated_at = now
    db.commit()

    final = {"executed": "success", "failed": "failed", "declined": "declined"}[status]
    return DecisionResult(final, approval, message)
