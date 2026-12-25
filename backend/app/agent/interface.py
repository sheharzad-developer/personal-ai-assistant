"""The contract between the app (Person 1) and the AI agent (Person 2).

For every chat message the app calls `Agent.run()`. If the reply proposes an
action that changes data (send an email, create an event...), the app stores it
and shows it to the user. Only after the user approves or declines does the app
call `Agent.resume()`, and only an approved action may be carried out.

To plug in the real agent, return it from get_agent() in app/agent/__init__.py.
Details and examples: docs/agent-integration.md.
"""

import uuid
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field


class UserContext(BaseModel):
    user_id: uuid.UUID
    full_name: str
    timezone: str  # IANA name, e.g. "Asia/Karachi"
    memory_enabled: bool


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AgentRequest(BaseModel):
    user: UserContext
    conversation_id: uuid.UUID
    message: str
    history: list[HistoryMessage] = Field(default_factory=list)  # earlier messages, oldest first
    memories: list[str] = Field(default_factory=list)  # always empty when the user turned memory off


class PlanStep(BaseModel):
    description: str
    status: Literal["done", "waiting", "pending", "failed"]  # "waiting" = needs the user's approval
    tool: str | None = None  # e.g. "gmail", "calendar"


class ProposedAction(BaseModel):
    """An action that sends, creates, updates or deletes data. Never carried out without approval."""

    type: str  # e.g. "send_email", "create_event"
    summary: str  # one line for the approval card
    details: dict[str, Any]  # exactly what the user sees and approves


class AgentReply(BaseModel):
    message: str
    status: Literal["completed", "awaiting_approval", "failed"]
    plan: list[PlanStep] = Field(default_factory=list)
    proposed_action: ProposedAction | None = None
    new_memories: list[str] = Field(default_factory=list)  # saved only if the user allows memory


class ActionDecision(BaseModel):
    action_id: uuid.UUID
    conversation_id: uuid.UUID
    user: UserContext
    type: str
    details: dict[str, Any]
    approved: bool


class ActionOutcome(BaseModel):
    status: Literal["executed", "declined", "failed"]
    message: str  # shown to the user, e.g. "Email sent to sam@example.com."
    result: dict[str, Any] | None = None  # e.g. {"message_id": "..."}


class Agent(Protocol):
    def run(self, request: AgentRequest) -> AgentReply:
        """Handle one chat message. Must not change any data itself: propose an action instead."""
        ...

    def resume(self, decision: ActionDecision) -> ActionOutcome:
        """Carry out an approved action, or drop a declined one."""
        ...
