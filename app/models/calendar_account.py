from datetime import datetime
from typing import Optional

from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CalendarAccount(Base):
    __tablename__ = "calendar_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255))
    provider_type: Mapped[str] = mapped_column(String(20))  # google, caldav, ical
    color: Mapped[str] = mapped_column(String(7), default="#6c8cff")
    is_active: Mapped[bool] = mapped_column(default=True)

    # Google OAuth
    google_access_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    google_refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    google_token_expiry: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    google_calendar_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # CalDAV
    caldav_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    caldav_username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    caldav_password: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=func.now())

    user: Mapped["User"] = relationship(back_populates="calendar_accounts")
    events: Mapped[list["CalendarEvent"]] = relationship(
        back_populates="calendar_account", cascade="all, delete-orphan"
    )
