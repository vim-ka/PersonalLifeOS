"""Calendar business logic: CRUD, sync, task integration."""

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.crypto import encrypt_password
from app.models.calendar_account import CalendarAccount
from app.models.calendar_event import CalendarEvent
from app.models.task import Task
from app.schemas.calendar import CalendarAccountCreate, EventCreate, EventUpdate, EventResponse

logger = logging.getLogger(__name__)


# --- Calendar Account CRUD ---

def create_calendar_account(
    db: Session, user_id: int, data: CalendarAccountCreate
) -> CalendarAccount:
    account = CalendarAccount(
        user_id=user_id,
        name=data.name,
        provider_type=data.provider_type,
        color=data.color,
        caldav_url=data.caldav_url,
        caldav_username=data.caldav_username,
        caldav_password=encrypt_password(data.caldav_password) if data.caldav_password else None,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def list_calendar_accounts(db: Session, user_id: int) -> list[CalendarAccount]:
    return (
        db.query(CalendarAccount)
        .filter(CalendarAccount.user_id == user_id)
        .all()
    )


def delete_calendar_account(db: Session, account_id: int) -> bool:
    account = db.get(CalendarAccount, account_id)
    if not account:
        return False
    db.delete(account)
    db.commit()
    return True


# --- Event CRUD ---

def create_event(db: Session, data: EventCreate) -> CalendarEvent:
    event = CalendarEvent(**data.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def update_event(db: Session, event_id: int, data: EventUpdate) -> CalendarEvent | None:
    event = db.get(CalendarEvent, event_id)
    if not event:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(event, field, value)
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: int) -> bool:
    event = db.get(CalendarEvent, event_id)
    if not event:
        return False
    db.delete(event)
    db.commit()
    return True


def get_events_in_range(
    db: Session, user_id: int, start: datetime, end: datetime
) -> list[EventResponse]:
    """Get all events + tasks-with-deadlines in a date range."""
    # Calendar events
    cal_accounts = (
        db.query(CalendarAccount)
        .filter(CalendarAccount.user_id == user_id, CalendarAccount.is_active == True)
        .all()
    )
    account_ids = [a.id for a in cal_accounts]
    color_map = {a.id: a.color for a in cal_accounts}

    events = []
    if account_ids:
        db_events = (
            db.query(CalendarEvent)
            .filter(
                CalendarEvent.calendar_account_id.in_(account_ids),
                CalendarEvent.start_time < end,
                (CalendarEvent.end_time > start) | (CalendarEvent.end_time.is_(None)),
            )
            .all()
        )
        for ev in db_events:
            events.append(EventResponse(
                id=ev.id,
                calendar_account_id=ev.calendar_account_id,
                source_id=ev.source_id,
                title=ev.title,
                description=ev.description,
                start_time=ev.start_time,
                end_time=ev.end_time,
                all_day=ev.all_day,
                location=ev.location,
                color=color_map.get(ev.calendar_account_id, "#6c8cff"),
                type="event",
            ))

    # Tasks with deadlines
    tasks = (
        db.query(Task)
        .filter(
            Task.user_id == user_id,
            Task.deadline.isnot(None),
            Task.deadline >= start,
            Task.deadline < end,
            Task.status != "done",
        )
        .all()
    )

    priority_colors = {
        "urgent": "#f05e5e", "high": "#f0a54e",
        "medium": "#6c8cff", "low": "#8b8fa3",
    }

    for task in tasks:
        events.append(EventResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            start_time=task.deadline,
            end_time=None,
            all_day=True,
            location=None,
            color=priority_colors.get(task.priority, "#4ecb71"),
            type="task",
            task_id=task.id,
        ))

    events.sort(key=lambda e: e.start_time)
    return events


def import_ics_events(
    db: Session, calendar_account_id: int, events_data: list[dict]
) -> int:
    """Import parsed .ics events into the database."""
    count = 0
    for ev in events_data:
        existing = (
            db.query(CalendarEvent)
            .filter(
                CalendarEvent.calendar_account_id == calendar_account_id,
                CalendarEvent.source_id == ev.get("source_id"),
            )
            .first()
        )
        if existing:
            continue

        event = CalendarEvent(
            calendar_account_id=calendar_account_id,
            source_id=ev.get("source_id"),
            title=ev["title"],
            description=ev.get("description"),
            start_time=ev["start_time"],
            end_time=ev.get("end_time"),
            all_day=ev.get("all_day", False),
            location=ev.get("location"),
        )
        db.add(event)
        count += 1
    db.commit()
    return count
