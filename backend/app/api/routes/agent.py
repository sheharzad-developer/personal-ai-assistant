import uuid

from fastapi import APIRouter

from app.api.deps import AgentDep, CurrentUser, SessionDep
from app.core import rate_limit
from app.core.config import settings
from app.schemas.agent import AgentStatusOut, ChatRequest, ChatResponse
from app.schemas.approval import ApprovalOut
from app.schemas.conversation import MessageOut
from app.services import agent as agent_service
from app.services.conversations import get_conversation

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/chat")
def chat(payload: ChatRequest, user: CurrentUser, db: SessionDep, agent: AgentDep) -> ChatResponse:
    """Send a message to the assistant. Leave out conversation_id to start a new conversation.

    Returns 409 agent_busy if the assistant is still handling an earlier message in the same conversation.
    """
    rate_limit.check(f"chat:user:{user.id}", settings.chat_rate_limit)
    result = agent_service.send_message(db, user, agent, payload.message, payload.conversation_id)
    assistant = MessageOut.model_validate(result.assistant_message)
    return ChatResponse(
        conversation_id=result.conversation.id,
        message=assistant.content,
        status=assistant.status,  # type: ignore[arg-type]  # always completed / pending_approval / failed here
        plan=assistant.plan or [],
        pending_approval=ApprovalOut.model_validate(result.approval) if result.approval else None,
        user_message=MessageOut.model_validate(result.user_message),
        assistant_message=assistant,
    )


@router.get("/status/{conversation_id}")
def status(conversation_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> AgentStatusOut:
    """What the agent is doing in a conversation, and what's waiting for your approval."""
    conversation = get_conversation(db, user, conversation_id)
    last = conversation.messages[-1] if conversation.messages else None
    return AgentStatusOut(
        conversation_id=conversation.id,
        status=conversation.agent_status,  # type: ignore[arg-type]
        pending_approvals=[ApprovalOut.model_validate(a) for a in agent_service.pending_approvals(db, conversation.id)],
        last_message=MessageOut.model_validate(last) if last else None,
        updated_at=conversation.updated_at,
    )
