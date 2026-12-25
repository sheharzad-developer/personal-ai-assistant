import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agent.interface import PlanStep

ActionStatus = Literal["pending", "executed", "declined", "failed"]


class ActionOut(BaseModel):
    """An action the agent proposed, waiting for (or past) the user's decision."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    type: str
    summary: str
    details: dict[str, Any]
    status: ActionStatus
    outcome_message: str | None
    result: dict[str, Any] | None
    created_at: datetime
    decided_at: datetime | None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    plan: list[PlanStep] | None
    status: str | None
    action: ActionOut | None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]


class ChatRequest(BaseModel):
    """Leave out conversation_id to start a new conversation."""

    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=4000)
    conversation_id: uuid.UUID | None = None


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    user_message: MessageOut
    reply: MessageOut  # includes the plan, the status and any action that needs approval
