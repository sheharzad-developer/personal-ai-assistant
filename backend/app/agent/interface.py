"""The contract between the app (Person 1) and the AI agent (Person 2).

For every chat message the app calls `Agent.run()`. If the reply proposes an
action that changes data (send an email, create an event...), the app stores it
as a pending approval and shows it to the user exactly as proposed. Only after
the user decides does the app call `Agent.resume()`, and only an approved
action may be carried out.

To plug in the real agent, return it from get_agent() in app/agent/__init__.py.
Details and examples: docs/agent-integration.md and docs/api-contract.md.
"""

import uuid
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

AgentStatus = Literal["completed", "pending_approval", "failed"]
Decision = Literal["approved", "declined"]


class UserContext(BaseModel):
    """Who is asking. Always taken from the signed-in session, never from the browser."""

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

    @property
    def user_id(self) -> uuid.UUID:
        return self.user.user_id


class PlanStep(BaseModel):
    description: str
    status: Literal["done", "waiting", "pending", "failed"]  # "waiting" = needs the user's approval
    tool: str | None = None  # e.g. "gmail", "calendar"


class ProposedAction(BaseModel):
    """An action that sends, creates, updates or deletes data. Never carried out without approval.

    The app gives it an action_id and returns it to the frontend as `pending_approval`.
    """

    action_type: str  # e.g. "send_email", "create_calendar_event"
    description: str  # one line for the approval card
    details: dict[str, Any]  # exactly what the user sees and approves


class AgentReply(BaseModel):
    message: str
    status: AgentStatus
    plan: list[PlanStep] = Field(default_factory=list)
    pending_approval: ProposedAction | None = None  # required when status is "pending_approval"
    new_memories: list[str] = Field(default_factory=list)  # saved only if the user allows memory


class ActionDecision(BaseModel):
    action_id: uuid.UUID
    decision: Decision
    conversation_id: uuid.UUID
    user: UserContext
    action_type: str
    details: dict[str, Any]  # the stored details the user saw: carry out exactly these

    @property
    def approved(self) -> bool:
        return self.decision == "approved"


class ActionResult(BaseModel):
    """The final result of a decided action."""

    status: Literal["success", "failed", "declined"]
    message: str  # shown to the user, e.g. "Your calendar event was created successfully."
    data: dict[str, Any] | None = None  # e.g. {"event_id": "..."}; stored, not shown


class Agent(Protocol):
    def run(self, request: AgentRequest) -> AgentReply:
        """Handle one chat message. Must not change any data itself: propose an action instead."""
        ...

    def resume(self, decision: ActionDecision) -> ActionResult:
        """Carry out an approved action, or drop a declined one."""
        ...
