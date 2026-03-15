"""Calendar provider factory."""

from app.core.crypto import decrypt_password
from app.models.calendar_account import CalendarAccount
from app.services.calendar.base import CalendarProvider
from app.services.calendar.caldav_provider import CalDAVProvider
from app.services.calendar.google_provider import GoogleCalendarProvider
from app.services.calendar.ical_provider import ICalProvider


def get_provider(cal_account: CalendarAccount) -> CalendarProvider:
    if cal_account.provider_type == "google":
        return GoogleCalendarProvider(
            access_token=decrypt_password(cal_account.google_access_token or ""),
            refresh_token=decrypt_password(cal_account.google_refresh_token or ""),
            token_expiry=cal_account.google_token_expiry,
        )
    elif cal_account.provider_type == "caldav":
        return CalDAVProvider(
            url=cal_account.caldav_url or "",
            username=cal_account.caldav_username or "",
            password=decrypt_password(cal_account.caldav_password or ""),
        )
    else:
        return ICalProvider()
