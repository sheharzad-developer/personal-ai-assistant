import uuid

from fastapi import APIRouter, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, SessionDep
from app.core.errors import ApiError
from app.models import Task, User
from app.schemas.task import TaskCreate, TaskOut, TaskStatus, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _get_own_task(db: Session, user: User, task_id: uuid.UUID) -> Task:
    # Filtering by user_id means nobody can see or change someone else's task.
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if task is None:
        raise ApiError(404, "task_not_found", "Task not found.")
    return task


@router.get("")
def list_tasks(user: CurrentUser, db: SessionDep, status: TaskStatus | None = None) -> list[TaskOut]:
    query = select(Task).where(Task.user_id == user.id)
    if status is not None:
        query = query.where(Task.status == status)
    query = query.order_by(Task.due_date.asc().nulls_last(), Task.created_at.desc())
    return [TaskOut.model_validate(task) for task in db.scalars(query)]


@router.post("", status_code=201)
def create_task(payload: TaskCreate, user: CurrentUser, db: SessionDep) -> TaskOut:
    task = Task(user_id=user.id, **payload.model_dump())
    db.add(task)
    db.commit()
    return TaskOut.model_validate(task)


@router.get("/{task_id}")
def get_task(task_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> TaskOut:
    return TaskOut.model_validate(_get_own_task(db, user, task_id))


@router.patch("/{task_id}")
def update_task(task_id: uuid.UUID, payload: TaskUpdate, user: CurrentUser, db: SessionDep) -> TaskOut:
    task = _get_own_task(db, user, task_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    return TaskOut.model_validate(task)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: uuid.UUID, user: CurrentUser, db: SessionDep) -> Response:
    db.delete(_get_own_task(db, user, task_id))
    db.commit()
    return Response(status_code=204)
