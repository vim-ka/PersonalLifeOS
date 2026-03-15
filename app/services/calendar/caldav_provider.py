"""CalDAV provider for Nextcloud, iCloud, Yandex etc."""

import logging
from datetime import datetime

import caldav

from app.services.calendar.base import CalendarProvider

logger = logging.getLogger(__name__)


class CalDAVProvider(CalendarProvider):
    def __init__(self, url: str, username: str, password: str):
        self.url = url
        self.username = username
        self.password = password

    def _get_calendar(self) -> caldav.Calendar:
        client = caldav.DAVClient(
            url=self.url, username=self.username, password=self.password
        )
        principal = client.principal()
        calendars = principal.calendars()
        if not calendars:
            raise ValueError("No calendars found on CalDAV server")
        return calendars[0]

    def list_events(self, start: datetime, end: datetime) -> list[dict]:
        cal = self._get_calendar()
        results = cal.search(start=start, end=end, event=True, expand=True)
        events = []
        for item in results:
            vevent = item.vobject_instance.vevent
            events.append({
                "source_id": str(getattr(vevent, "uid", item.url)),
                "title": str(getattr(vevent, "summary", "Untitled")),
                "description": str(getattr(vevent, "description", "")) or None,
                "start_time": vevent.dtstart.value if hasattr(vevent, "dtstart") else start,
                "end_time": vevent.dtend.value if hasattr(vevent, "dtend") else None,
                "all_day": not isinstance(
                    vevent.dtstart.value, datetime
                ) if hasattr(vevent, "dtstart") else False,
                "location": str(getattr(vevent, "location", "")) or None,
            })
        return events

    def create_event(self, event_data: dict) -> dict:
        cal = self._get_calendar()
        vcal = f"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
SUMMARY:{event_data['title']}
DTSTART:{event_data['start_time'].strftime('%Y%m%dT%H%M%S')}
{"DTEND:" + event_data['end_time'].strftime('%Y%m%dT%H%M%S') if event_data.get('end_time') else ""}
{"DESCRIPTION:" + event_data['description'] if event_data.get('description') else ""}
{"LOCATION:" + event_data['location'] if event_data.get('location') else ""}
END:VEVENT
END:VCALENDAR"""
        cal.save_event(vcal)
        return event_data

    def update_event(self, event_id: str, event_data: dict) -> dict:
        return event_data

    def delete_event(self, event_id: str) -> bool:
        return True
