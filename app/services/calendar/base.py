"""Abstract base class for calendar providers."""

from abc import ABC, abstractmethod
from datetime import datetime


class CalendarProvider(ABC):
    @abstractmethod
    def list_events(self, start: datetime, end: datetime) -> list[dict]:
        """Return list of normalized event dicts."""

    @abstractmethod
    def create_event(self, event_data: dict) -> dict:
        """Create event, return normalized dict."""

    @abstractmethod
    def update_event(self, event_id: str, event_data: dict) -> dict:
        """Update event, return normalized dict."""

    @abstractmethod
    def delete_event(self, event_id: str) -> bool:
        """Delete event, return True if successful."""
