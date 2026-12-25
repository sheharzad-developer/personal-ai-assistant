import uuid

from fastapi import APIRouter, Response

from app.api.deps import CurrentUser, SessionDep
from app.schemas.conversation import ConversationCreate, ConversationDetail, ConversationOut
from app.services import conversations as service

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("")
def list_conversations(user: CurrentUser, db: SessionDep) -> list[ConversationOut]:
    """Your conversations, most recently active first."""
    return [ConversationOut.model_validate(c) for c in service.list_conversations(db, user)]


@router.post("", status_code=201)
def create_conversation(user: CurrentUser, db: SessionDep, payload: ConversationCreate | None = None) -> ConversationDetail:
    """Start an empty conversation. (POST /api/agent/chat without a conversation_id also starts one.)"""
    conversation = service.create_conversation(db, user, payload.title if payload else None)
    return ConversationDetail.model_validate(conversation)


@router.get("/{conversation_id}")
def get_conversation(conversation_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> ConversationDetail:
    return ConversationDetail.model_validate(service.get_conversation(db, user, conversation_id))


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> Response:
    """Also deletes its messages and approvals."""
    db.delete(service.get_conversation(db, user, conversation_id))
    db.commit()
    return Response(status_code=204)
