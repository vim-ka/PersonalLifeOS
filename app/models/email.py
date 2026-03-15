from datetime import datetime
from typing import Optional

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Email(Base):
    __tablename__ = "emails"

    id: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = mapped_column(String(50), nullable=False)
    folder_id: Mapped[int] = mapped_column(
        ForeignKey("folders.id", ondelete="CASCADE")
    )
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE")
    )
    date: Mapped[str] = mapped_column(String(100))
    sender: Mapped[str] = mapped_column(String(512))
    recipient: Mapped[str] = mapped_column(String(512))
    subject: Mapped[Optional[str]] = mapped_column(String(1000))
    content: Mapped[Optional[str]] = mapped_column(Text)
    html_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    message_id: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    in_reply_to: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    thread_id: Mapped[Optional[str]] = mapped_column(String(512), nullable=True, index=True)
    has_attachments: Mapped[bool] = mapped_column(default=False)
    read_status: Mapped[bool] = mapped_column(default=False)
    starred: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=func.now())

    __table_args__ = (
        UniqueConstraint("uid", "folder_id", "account_id"),
    )

    account: Mapped["Account"] = relationship(back_populates="emails")
    folder: Mapped["Folder"] = relationship(back_populates="emails")
    tasks: Mapped[list["Task"]] = relationship(back_populates="source_email")
    labels: Mapped[list["Label"]] = relationship(
        secondary="email_labels", back_populates="emails"
    )
