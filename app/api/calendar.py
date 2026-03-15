"""Calendar API: accounts, events, sync, import/export."""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.calendar import (
    CalendarAccountCreate,
    CalendarAccountResponse,
    EventCreate,
    EventResponse,
    EventUpdate,
)
from app.services import calendar_service
from app.services.calendar.ical_provider import generate_ics, parse_ics

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


# --- Calendar Accounts ---

@router.get("/accounts", response_model=list[CalendarAccountResponse])
def list_accounts(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return calendar_service.list_calendar_accounts(db, user.id)


@router.post("/accounts", response_model=CalendarAccountResponse, status_code=201)
def create_account(
    data: CalendarAccountCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return calendar_service.create_calendar_account(db, user.id, data)


@router.delete("/accounts/{account_id}", status_code=204)
def delete_account(
    account_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not calendar_service.delete_calendar_account(db, account_id):
        raise HTTPException(404, "Calendar account not found")


# --- Events ---

@router.get("/events", response_model=list[EventResponse])
def list_events(
    start: str = Query(..., description="ISO date, e.g. 2026-03-01"),
    end: str = Query(..., description="ISO date, e.g. 2026-04-01"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start_dt = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end)
    return calendar_service.get_events_in_range(db, user.id, start_dt, end_dt)


@router.post("/events", response_model=EventResponse, status_code=201)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = calendar_service.create_event(db, data)
    return EventResponse(
        id=event.id,
        calendar_account_id=event.calendar_account_id,
        source_id=event.source_id,
        title=event.title,
        description=event.description,
        start_time=event.start_time,
        end_time=event.end_time,
        all_day=event.all_day,
        location=event.location,
        type="event",
    )


@router.put("/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = calendar_service.update_event(db, event_id, data)
    if not event:
        raise HTTPException(404, "Event not found")
    return EventResponse(
        id=event.id,
        calendar_account_id=event.calendar_account_id,
        source_id=event.source_id,
        title=event.title,
        description=event.description,
        start_time=event.start_time,
        end_time=event.end_time,
        all_day=event.all_day,
        location=event.location,
        type="event",
    )


@router.delete("/events/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not calendar_service.delete_event(db, event_id):
        raise HTTPException(404, "Event not found")


# --- Import / Export ---

@router.post("/import")
async def import_ics(
    calendar_account_id: int = Query(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    content = await file.read()
    events = parse_ics(content)
    count = calendar_service.import_ics_events(db, calendar_account_id, events)
    return {"imported": count}


@router.get("/export")
def export_ics(
    start: str = Query(...),
    end: str = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start_dt = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end)
    events = calendar_service.get_events_in_range(db, user.id, start_dt, end_dt)
    events_data = [
        {
            "title": e.title,
            "description": e.description,
            "start_time": e.start_time,
            "end_time": e.end_time,
            "location": e.location,
            "source_id": e.source_id or f"lifeos-{e.id}",
        }
        for e in events
    ]
    ics_content = generate_ics(events_data)
    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={"Content-Disposition": "attachment; filename=calendar.ics"},
    )
