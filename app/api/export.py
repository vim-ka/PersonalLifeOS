"""Data export: tasks CSV, emails backup."""

import csv
import io
import json

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.task import Task
from app.models.email import Email
from app.models.user import User
from app.services import account_service

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/tasks/csv")
def export_tasks_csv(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tasks = db.query(Task).filter(Task.user_id == user.id).order_by(Task.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Title", "Status", "Priority", "Deadline", "Description", "Created"])
    for t in tasks:
        writer.writerow([
            t.id, t.title, t.status, t.priority,
            t.deadline.isoformat() if t.deadline else "",
            (t.description or "")[:500],
            t.created_at.isoformat(),
        ])

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=tasks.csv"},
    )


@router.get("/tasks/json")
def export_tasks_json(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tasks = db.query(Task).filter(Task.user_id == user.id).order_by(Task.created_at.desc()).all()
    data = [
        {
            "id": t.id, "title": t.title, "status": t.status,
            "priority": t.priority,
            "deadline": t.deadline.isoformat() if t.deadline else None,
            "description": t.description,
            "created_at": t.created_at.isoformat(),
        }
        for t in tasks
    ]
    return Response(
        content=json.dumps(data, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=tasks.json"},
    )


@router.get("/emails/json")
def export_emails_json(
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    accounts = account_service.list_accounts(db, user.id)
    account_ids = [a.id for a in accounts]
    if not account_ids:
        return Response(content="[]", media_type="application/json")

    emails = (
        db.query(Email)
        .filter(Email.account_id.in_(account_ids))
        .order_by(Email.date.desc())
        .limit(5000)
        .all()
    )

    data = [
        {
            "id": e.id, "uid": e.uid, "date": e.date,
            "sender": e.sender, "recipient": e.recipient,
            "subject": e.subject, "has_attachments": e.has_attachments,
        }
        for e in emails
    ]
    return Response(
        content=json.dumps(data, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=emails.json"},
    )
