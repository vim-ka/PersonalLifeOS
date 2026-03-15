"""Task CRUD and email-to-task conversion."""

import logging

from sqlalchemy.orm import Session

from app.models.email import Email
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskHints, TaskUpdate
from app.services.ai_service import extract_task_hints

logger = logging.getLogger(__name__)


def create_task(db: Session, data: TaskCreate, user_id: int) -> Task:
    task = Task(**data.model_dump(), user_id=user_id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: int) -> Task | None:
    return db.get(Task, task_id)


def list_tasks(
    db: Session,
    user_id: int,
    status: str | None = None,
    priority: str | None = None,
    account_id: int | None = None,
) -> list[Task]:
    q = db.query(Task).filter(Task.user_id == user_id)
    if status:
        q = q.filter(Task.status == status)
    if priority:
        q = q.filter(Task.priority == priority)
    if account_id:
        q = q.filter(Task.account_id == account_id)
    return q.order_by(Task.created_at.desc()).all()


def update_task(db: Session, task_id: int, data: TaskUpdate) -> Task | None:
    task = db.get(Task, task_id)
    if not task:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> bool:
    task = db.get(Task, task_id)
    if not task:
        return False
    db.delete(task)
    db.commit()
    return True


def create_task_from_email(db: Session, email_id: int, user_id: int) -> tuple[Task, TaskHints]:
    email_obj = db.get(Email, email_id)
    if not email_obj:
        raise ValueError(f"Email {email_id} not found")

    hints = extract_task_hints(email_obj.subject or "", email_obj.content or "")

    task = Task(
        title=hints.suggested_title,
        description=f"From: {email_obj.sender}\nDate: {email_obj.date}\n\n{email_obj.content or ''}",
        status="open",
        priority=hints.suggested_priority,
        deadline=hints.suggested_deadline,
        source_email_id=email_obj.id,
        account_id=email_obj.account_id,
        user_id=user_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    logger.info("Task created from email %d: %s", email_id, task.title)
    return task, hints
