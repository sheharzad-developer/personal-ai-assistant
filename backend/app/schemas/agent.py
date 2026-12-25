"""The agent API: the shapes the frontend sends and receives (see docs/api-contract.md)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agent.interface import PlanStep
from app.schemas.approval import ApprovalOut
from app.schemas.conversation import ConversationStatus, MessageOut


class ChatRequest(BaseModel):
    """Leave out conversation_id to start a new conversation.

    There is no user_id field: the user is always the one signed in.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=4000)
    conversation_id: uuid.UUID | None = None


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message: str  # the assistant's reply
    status: Literal["completed", "pending_approval", "failed"]
    plan: list[PlanStep]
    pending_approval: ApprovalOut | None
    # The two stored messages, so the client can show them without reloading the conversation.
    user_message: MessageOut
    assistant_message: MessageOut


class AgentStatusOut(BaseModel):
    conversation_id: uuid.UUID
    status: ConversationStatus
    pending_approvals: list[ApprovalOut]  # oldest first
    last_message: MessageOut | None
    updated_at: datetime


class DecisionResponse(BaseModel):
    """The contract's final result (status + message), plus what changed."""

    status: Literal["success", "failed", "declined"]
    message: str
    approval: ApprovalOut
    assistant_message: MessageOut  # the outcome message added to the conversation
