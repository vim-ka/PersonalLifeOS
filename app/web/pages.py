"""HTML page routes (Jinja2 templates)."""

import json
import os
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.core.auth import require_login
from app.database import get_db
from app.models.calendar_event import CalendarEvent
from app.models.email import Email
from app.models.folder import Folder
from app.models.task import Task
from app.models.user import User
from app.services import account_service, calendar_service, email_service, rule_service, task_service

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

router = APIRouter(tags=["pages"])


def _sidebar_ctx(db: Session, user: User) -> dict:
    accounts = account_service.list_accounts(db, user.id)
    sidebar_accounts = []
    for acc in accounts:
        folders = db.query(Folder).filter(Folder.account_id == acc.id).all()
        # Count unread for this account
        unread = db.query(func.count(Email.id)).filter(
            Email.account_id == acc.id, Email.read_status == False
        ).scalar() or 0
        sidebar_accounts.append({"account": acc, "folders": folders, "unread": unread})
    return {"current_user": user, "sidebar_accounts": sidebar_accounts}


# --- Auth pages (no sidebar) ---

@router.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if user_id:
        user = db.get(User, user_id)
        if user:
            from fastapi.responses import RedirectResponse
            return RedirectResponse(url="/", status_code=303)
        request.session.clear()
    return templates.TemplateResponse("login.html", {"request": request})


@router.get("/register")
def register_page(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if user_id:
        user = db.get(User, user_id)
        if user:
            from fastapi.responses import RedirectResponse
            return RedirectResponse(url="/", status_code=303)
        request.session.clear()
    return templates.TemplateResponse("register.html", {"request": request})


# --- Authenticated pages ---

@router.get("/")
def index(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_login),
):
    ctx = _sidebar_ctx(db, user)

    # Stats
    account_ids = [item["account"].id for item in ctx["sidebar_accounts"]]
    total_emails = 0
    unread_emails = 0
    if account_ids:
        total_emails = db.query(func.count(Email.id)).filter(Email.account_id.in_(account_ids)).scalar() or 0
        unread_emails = db.query(func.count(Email.id)).filter(
            Email.account_id.in_(account_ids), Email.read_status == False
        ).scalar() or 0

    open_tasks = db.query(func.count(Task.id)).filter(
        Task.user_id == user.id, Task.status.in_(["open", "in_progress"])
    ).scalar() or 0

    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)
    cal_account_ids = [ca.id for ca in calendar_service.list_calendar_accounts(db, user.id)]
    events_today = 0
    if cal_account_ids:
        events_today = db.query(func.count(CalendarEvent.id)).filter(
            CalendarEvent.calendar_account_id.in_(cal_account_ids),
            CalendarEvent.start_time >= datetime.combine(today, datetime.min.time()),
            CalendarEvent.start_time < datetime.combine(tomorrow, datetime.min.time()),
        ).scalar() or 0

    stats = {
        "total_emails": total_emails,
        "unread_emails": unread_emails,
        "open_tasks": open_tasks,
        "events_today": events_today,
    }

    # Tasks + deadlines
    tasks = task_service.list_tasks(db, user.id, status="open")

    deadlines = (
        db.query(Task)
        .filter(
            Task.user_id == user.id,
            Task.deadline.isnot(None),
            Task.status != "done",
        )
        .order_by(Task.deadline.asc())
        .limit(10)
        .all()
    )

    now = datetime.now()
    for d in deadlines:
        d._is_today = d.deadline.date() == today
        d._is_overdue = d.deadline < now

    deadlines_json = json.dumps([
        {"title": d.title, "deadline": d.deadline.isoformat(), "priority": d.priority}
        for d in deadlines
    ])

    # Recent emails
    recent_emails = []
    if account_ids:
        recent_emails = (
            db.query(Email)
            .filter(Email.account_id.in_(account_ids))
            .order_by(Email.created_at.desc())
            .limit(5)
            .all()
        )

    return templates.TemplateResponse("index.html", {
        "request": request,
        **ctx,
        "tasks": tasks,
        "stats": stats,
        "deadlines": deadlines,
        "deadlines_json": deadlines_json,
        "recent_emails": recent_emails,
    })


@router.get("/accounts/{account_id}/emails")
def emails_page(
    request: Request,
    account_id: int,
    folder_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_login),
):
    account = account_service.get_account(db, account_id)
    folders = db.query(Folder).filter(Folder.account_id == account_id).all()
    emails = []
    selected_folder = None
    if folder_id:
        emails = email_service.list_emails_in_folder(db, folder_id, limit=100)
        selected_folder = db.get(Folder, folder_id)
    ctx = _sidebar_ctx(db, user)
    return templates.TemplateResponse("emails.html", {
        "request": request,
        **ctx,
        "account": account,
        "folders": folders,
        "emails": emails,
        "selected_folder": selected_folder,
    })


@router.get("/accounts/{account_id}/rules")
def rules_page(
    request: Request,
    account_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_login),
):
    account = account_service.get_account(db, account_id)
    rules = rule_service.get_rules(db, account_id)
    ctx = _sidebar_ctx(db, user)
    return templates.TemplateResponse("rules.html", {
        "request": request,
        **ctx,
        "account": account,
        "rules": rules,
    })


@router.get("/tasks")
def tasks_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_login),
):
    columns = {
        "open": task_service.list_tasks(db, user.id, status="open"),
        "in_progress": task_service.list_tasks(db, user.id, status="in_progress"),
        "done": task_service.list_tasks(db, user.id, status="done"),
    }
    ctx = _sidebar_ctx(db, user)
    return templates.TemplateResponse("tasks.html", {
        "request": request,
        **ctx,
        "columns": columns,
    })


@router.get("/calendar")
def calendar_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_login),
):
    cal_accounts = calendar_service.list_calendar_accounts(db, user.id)
    ctx = _sidebar_ctx(db, user)
    return templates.TemplateResponse("calendar.html", {
        "request": request,
        **ctx,
        "calendar_accounts": cal_accounts,
    })


@router.get("/settings")
def settings_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_login),
):
    ctx = _sidebar_ctx(db, user)
    cal_accounts = calendar_service.list_calendar_accounts(db, user.id)
    return templates.TemplateResponse("settings.html", {
        "request": request,
        **ctx,
        "calendar_accounts": cal_accounts,
        "sync_interval": settings.SYNC_INTERVAL_MINUTES,
    })
