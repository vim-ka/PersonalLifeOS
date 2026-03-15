from typing import Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Folder(Base):
    __tablename__ = "folders"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("folders.id"), nullable=True
    )
    folder_name: Mapped[str] = mapped_column(String(255))
    imap_path: Mapped[str] = mapped_column(String(512))
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE")
    )

    account: Mapped["Account"] = relationship(back_populates="folders")
    parent: Mapped[Optional["Folder"]] = relationship(
        remote_side="Folder.id"
    )
    emails: Mapped[list["Email"]] = relationship(
        back_populates="folder", cascade="all, delete-orphan"
    )
