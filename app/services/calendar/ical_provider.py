"""iCal .ics file import/export provider."""

import logging
from datetime import datetime, date

from icalendar import Calendar, Event

from app.services.calendar.base import CalendarProvider

logger = logging.getLogger(__name__)


class ICalProvider(CalendarProvider):
    def list_events(self, start: datetime, end: datetime) -> list[dict]:
        return []  # iCal is import-only, events are stored locally

    def create_event(self, event_data: dict) -> dict:
        return event_data

    def update_event(self, event_id: str, event_data: dict) -> dict:
        return event_data

    def delete_event(self, event_id: str) -> bool:
        return True


def parse_ics(content: bytes) -> list[dict]:
    """Parse .ics file content into list of event dicts."""
    cal = Calendar.from_ical(content)
    events = []
    for component in cal.walk():
        if component.name != "VEVENT":
            continue
        dtstart = component.get("dtstart")
        dtend = component.get("dtend")

        start_dt = dtstart.dt if dtstart else None
        end_dt = dtend.dt if dtend else None
        if not start_dt:
            continue

        all_day = isinstance(start_dt, date) and not isinstance(start_dt, datetime)
        if all_day:
            start_dt = datetime(start_dt.year, start_dt.month, start_dt.day)
            if end_dt and isinstance(end_dt, date) and not isinstance(end_dt, datetime):
                end_dt = datetime(end_dt.year, end_dt.month, end_dt.day)

        events.append({
            "source_id": str(component.get("uid", "")),
            "title": str(component.get("summary", "Untitled")),
            "description": str(component.get("description", "")) or None,
            "start_time": start_dt,
            "end_time": end_dt,
            "all_day": all_day,
            "location": str(component.get("location", "")) or None,
        })
    return events


def generate_ics(events: list[dict]) -> bytes:
    """Generate .ics file content from list of event dicts."""
    cal = Calendar()
    cal.add("prodid", "-//Personal Life OS//EN")
    cal.add("version", "2.0")

    for ev in events:
        event = Event()
        event.add("summary", ev["title"])
        event.add("dtstart", ev["start_time"])
        if ev.get("end_time"):
            event.add("dtend", ev["end_time"])
        if ev.get("description"):
            event.add("description", ev["description"])
        if ev.get("location"):
            event.add("location", ev["location"])
        if ev.get("source_id"):
            event.add("uid", ev["source_id"])
        cal.add_component(event)

    return cal.to_ical()
