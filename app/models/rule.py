from typing import Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    sender_filter: Mapped[Optional[str]] = mapped_column(String(255))
    subject_filter: Mapped[Optional[str]] = mapped_column(String(255))
    save_path: Mapped[str] = mapped_column(String(512), nullable=False)
    filename_template: Mapped[Optional[str]] = mapped_column(String(255))
    use_date_folder: Mapped[bool] = mapped_column(default=False)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE")
    )
    files_count: Mapped[int] = mapped_column(default=0)

    account: Mapped["Account"] = relationship(back_populates="rules")
