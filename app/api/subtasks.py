"""Subtask/checklist management for tasks."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.subtask import Subtask
from app.models.task import Task
from app.models.user import User

router = APIRouter(prefix="/api/tasks/{task_id}/subtasks", tags=["subtasks"])


class SubtaskCreate(BaseModel):
    title: str


class SubtaskResponse(BaseModel):
    id: int
    title: str
    done: bool
    sort_order: int
    model_config = {"from_attributes": True}


@router.get("", response_model=list[SubtaskResponse])
def list_subtasks(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.get(Task, task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(404)
    return db.query(Subtask).filter(Subtask.task_id == task_id).order_by(Subtask.sort_order).all()


@router.post("", response_model=SubtaskResponse, status_code=201)
def create_subtask(
    task_id: int, data: SubtaskCreate,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    task = db.get(Task, task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(404)
    max_order = db.query(Subtask).filter(Subtask.task_id == task_id).count()
    subtask = Subtask(task_id=task_id, title=data.title, sort_order=max_order)
    db.add(subtask)
    db.commit()
    db.refresh(subtask)
    return subtask


@router.put("/{subtask_id}/toggle", response_model=SubtaskResponse)
def toggle_subtask(
    task_id: int, subtask_id: int,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    subtask = db.get(Subtask, subtask_id)
    if not subtask or subtask.task_id != task_id:
        raise HTTPException(404)
    subtask.done = not subtask.done
    db.commit()
    db.refresh(subtask)
    return subtask


@router.delete("/{subtask_id}", status_code=204)
def delete_subtask(
    task_id: int, subtask_id: int,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    subtask = db.get(Subtask, subtask_id)
    if not subtask or subtask.task_id != task_id:
        raise HTTPException(404)
    db.delete(subtask)
    db.commit()
