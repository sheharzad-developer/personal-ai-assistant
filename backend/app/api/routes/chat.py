import uuid

from fastapi import APIRouter, Response
from sqlalchemy import select

from app.api.deps import AgentDep, CurrentUser, SessionDep
from app.models import Conversation
from app.schemas.chat import ChatRequest, ChatResponse, ConversationDetail, ConversationOut, MessageOut
from app.services import chat as chat_service

router = APIRouter(tags=["chat"])


@router.post("/chat")
def chat(payload: ChatRequest, user: CurrentUser, db: SessionDep, agent: AgentDep) -> ChatResponse:
    """Send a message to the assistant. Leave out conversation_id to start a new conversation."""
    conversation, user_message, reply = chat_service.send_message(
        db, user, agent, payload.message, payload.conversation_id
    )
    return ChatResponse(
        conversation_id=conversation.id,
        user_message=MessageOut.model_validate(user_message),
        reply=MessageOut.model_validate(reply),
    )


@router.get("/conversations")
def list_conversations(user: CurrentUser, db: SessionDep) -> list[ConversationOut]:
    query = select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc())
    return [ConversationOut.model_validate(c) for c in db.scalars(query)]


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> ConversationDetail:
    return ConversationDetail.model_validate(chat_service.get_conversation(db, user, conversation_id))


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> Response:
    db.delete(chat_service.get_conversation(db, user, conversation_id))
    db.commit()
    return Response(status_code=204)
