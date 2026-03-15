from datetime import datetime

from pydantic import BaseModel


class CalendarAccountCreate(BaseModel):
    name: str
    provider_type: str  # google, caldav, ical
    color: str = "#6c8cff"
    caldav_url: str | None = None
    caldav_username: str | None = None
    caldav_password: str | None = None


class CalendarAccountResponse(BaseModel):
    id: int
    name: str
    provider_type: str
    color: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class EventCreate(BaseModel):
    calendar_account_id: int
    title: str
    description: str | None = None
    start_time: datetime
    end_time: datetime | None = None
    all_day: bool = False
    location: str | None = None


class EventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    all_day: bool | None = None
    location: str | None = None


class EventResponse(BaseModel):
    id: int
    calendar_account_id: int | None = None
    source_id: str | None = None
    title: str
    description: str | None
    start_time: datetime
    end_time: datetime | None
    all_day: bool
    location: str | None
    color: str = "#6c8cff"
    type: str = "event"  # "event" or "task"
    task_id: int | None = None

    model_config = {"from_attributes": True}
