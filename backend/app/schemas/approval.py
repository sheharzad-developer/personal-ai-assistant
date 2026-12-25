import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

ApprovalStatus = Literal["pending", "executed", "declined", "failed"]


class ApprovalOut(BaseModel):
    """An action the agent proposed, waiting for (or past) the user's decision.

    Its first four fields are the contract's `pending_approval` object.
    """

    model_config = ConfigDict(from_attributes=True)

    action_id: uuid.UUID = Field(validation_alias=AliasChoices("action_id", "id"))
    action_type: str
    description: str
    details: dict[str, Any]
    conversation_id: uuid.UUID
    status: ApprovalStatus
    result_message: str | None  # the user-readable outcome, once decided
    result: dict[str, Any] | None
    created_at: datetime
    decided_at: datetime | None


class DecisionRequest(BaseModel):
    decision: Literal["approved", "declined"]
    # Optional, as in the contract's example; must match the action in the URL when sent.
    action_id: uuid.UUID | None = None
