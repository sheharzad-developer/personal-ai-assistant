import uuid

from fastapi import APIRouter, Response
from sqlalchemy import delete, select

from app.api.deps import CurrentUser, SessionDep
from app.core.errors import ApiError
from app.models import Memory
from app.schemas.memory import MemoryOut

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("")
def list_memories(user: CurrentUser, db: SessionDep) -> list[MemoryOut]:
    query = select(Memory).where(Memory.user_id == user.id).order_by(Memory.created_at.desc())
    return [MemoryOut.model_validate(memory) for memory in db.scalars(query)]


@router.delete("/{memory_id}", status_code=204)
def delete_memory(memory_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> Response:
    memory = db.scalar(select(Memory).where(Memory.id == memory_id, Memory.user_id == user.id))
    if memory is None:
        raise ApiError(404, "memory_not_found", "Memory not found.")
    db.delete(memory)
    db.commit()
    return Response(status_code=204)


@router.delete("", status_code=204)
def delete_all_memories(user: CurrentUser, db: SessionDep) -> Response:
    db.execute(delete(Memory).where(Memory.user_id == user.id))
    db.commit()
    return Response(status_code=204)
