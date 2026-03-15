from sqlalchemy import ForeignKey, String, Table, Column, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# Many-to-many: emails <-> labels
email_labels = Table(
    "email_labels",
    Base.metadata,
    Column("email_id", Integer, ForeignKey("emails.id", ondelete="CASCADE"), primary_key=True),
    Column("label_id", Integer, ForeignKey("labels.id", ondelete="CASCADE"), primary_key=True),
)


class Label(Base):
    __tablename__ = "labels"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(7), default="#6c8cff")

    emails: Mapped[list["Email"]] = relationship(
        secondary=email_labels, back_populates="labels"
    )
