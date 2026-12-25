import uuid
from typing import Literal

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import AgentDep, CurrentUser, SessionDep
from app.core.errors import ApiError
from app.models import PendingAction
from app.schemas.agent import DecisionResponse
from app.schemas.approval import ApprovalOut, DecisionRequest
from app.schemas.conversation import MessageOut
from app.services import approvals as approval_service

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("")
def list_approvals(
    user: CurrentUser,
    db: SessionDep,
    status: Literal["pending", "decided"] = "pending",
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ApprovalOut]:
    """Actions waiting for your decision (newest first), or past decisions (most recent first)."""
    query = select(PendingAction).where(PendingAction.user_id == user.id)
    if status == "pending":
        query = query.where(PendingAction.status == "pending").order_by(PendingAction.created_at.desc())
    else:
        query = query.where(PendingAction.status != "pending").order_by(PendingAction.decided_at.desc())
    return [ApprovalOut.model_validate(action) for action in db.scalars(query.limit(limit))]


@router.get("/{action_id}")
def get_approval(action_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> ApprovalOut:
    return ApprovalOut.model_validate(approval_service.get_approval(db, user, action_id))


@router.post("/{action_id}/decision")
def decide(
    action_id: uuid.UUID, payload: DecisionRequest, user: CurrentUser, db: SessionDep, agent: AgentDep
) -> DecisionResponse:
    """Approve or decline an action. Only an approved action is carried out. 409 if already decided."""
    if payload.action_id is not None and payload.action_id != action_id:
        raise ApiError(400, "action_id_mismatch", "The action_id in the body doesn't match the URL.")
    result = approval_service.decide(db, user, agent, action_id, approved=payload.decision == "approved")
    return DecisionResponse(
        status=result.status,
        message=result.message.content,
        approval=ApprovalOut.model_validate(result.approval),
        assistant_message=MessageOut.model_validate(result.message),
    )
