"""Google Calendar provider using OAuth2."""

import logging
from datetime import datetime

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from app.services.calendar.base import CalendarProvider

logger = logging.getLogger(__name__)


class GoogleCalendarProvider(CalendarProvider):
    def __init__(self, access_token: str, refresh_token: str, token_expiry: datetime | None = None):
        self.credentials = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
        )

    def _service(self):
        return build("calendar", "v3", credentials=self.credentials)

    def list_events(self, start: datetime, end: datetime) -> list[dict]:
        service = self._service()
        result = service.events().list(
            calendarId="primary",
            timeMin=start.isoformat() + "Z",
            timeMax=end.isoformat() + "Z",
            singleEvents=True,
            orderBy="startTime",
            maxResults=500,
        ).execute()

        events = []
        for item in result.get("items", []):
            start_raw = item.get("start", {})
            end_raw = item.get("end", {})
            all_day = "date" in start_raw

            if all_day:
                start_dt = datetime.fromisoformat(start_raw["date"])
                end_dt = datetime.fromisoformat(end_raw["date"]) if end_raw.get("date") else None
            else:
                start_dt = datetime.fromisoformat(start_raw.get("dateTime", ""))
                end_dt = datetime.fromisoformat(end_raw.get("dateTime", "")) if end_raw.get("dateTime") else None

            events.append({
                "source_id": item["id"],
                "title": item.get("summary", "Untitled"),
                "description": item.get("description"),
                "start_time": start_dt,
                "end_time": end_dt,
                "all_day": all_day,
                "location": item.get("location"),
            })
        return events

    def create_event(self, event_data: dict) -> dict:
        service = self._service()
        body = {
            "summary": event_data["title"],
            "description": event_data.get("description", ""),
            "location": event_data.get("location", ""),
        }
        if event_data.get("all_day"):
            body["start"] = {"date": event_data["start_time"].strftime("%Y-%m-%d")}
            body["end"] = {"date": (event_data.get("end_time") or event_data["start_time"]).strftime("%Y-%m-%d")}
        else:
            body["start"] = {"dateTime": event_data["start_time"].isoformat()}
            body["end"] = {"dateTime": (event_data.get("end_time") or event_data["start_time"]).isoformat()}

        result = service.events().insert(calendarId="primary", body=body).execute()
        event_data["source_id"] = result["id"]
        return event_data

    def update_event(self, event_id: str, event_data: dict) -> dict:
        service = self._service()
        body = {}
        if "title" in event_data:
            body["summary"] = event_data["title"]
        if "description" in event_data:
            body["description"] = event_data["description"]
        service.events().patch(calendarId="primary", eventId=event_id, body=body).execute()
        return event_data

    def delete_event(self, event_id: str) -> bool:
        service = self._service()
        service.events().delete(calendarId="primary", eventId=event_id).execute()
        return True
