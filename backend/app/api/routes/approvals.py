import uuid
from typing import Literal

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import AgentDep, CurrentUser, SessionDep
from app.models import PendingAction
from app.schemas.approval import DecisionRequest, DecisionResponse
from app.schemas.chat import ActionOut, MessageOut
from app.services import approvals as approval_service

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("")
def list_approvals(
    user: CurrentUser,
    db: SessionDep,
    status: Literal["pending", "decided"] = "pending",
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ActionOut]:
    """Actions waiting for your decision (newest first), or past decisions."""
    query = select(PendingAction).where(PendingAction.user_id == user.id)
    if status == "pending":
        query = query.where(PendingAction.status == "pending").order_by(PendingAction.created_at.desc())
    else:
        query = query.where(PendingAction.status != "pending").order_by(PendingAction.decided_at.desc())
    return [ActionOut.model_validate(action) for action in db.scalars(query.limit(limit))]


@router.post("/{action_id}")
def decide(
    action_id: uuid.UUID, payload: DecisionRequest, user: CurrentUser, db: SessionDep, agent: AgentDep
) -> DecisionResponse:
    """Approve or decline an action. Returns 409 if it was already decided."""
    action, message = approval_service.decide(db, user, agent, action_id, approved=payload.decision == "approved")
    return DecisionResponse(action=ActionOut.model_validate(action), message=MessageOut.model_validate(message))
