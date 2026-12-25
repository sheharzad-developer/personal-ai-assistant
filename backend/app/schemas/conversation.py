import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agent.interface import PlanStep
from app.schemas.approval import ApprovalOut

ConversationStatus = Literal["idle", "running", "completed", "pending_approval", "failed"]


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    plan: list[PlanStep] | None
    # Assistant messages: completed, pending_approval or failed; executed/declined for an approval outcome.
    status: str | None
    approval: ApprovalOut | None  # the action this reply proposed, with its current status
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    agent_status: ConversationStatus
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]


class ConversationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)  # defaults to "New conversation"
