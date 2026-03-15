"""Email CRUD operations."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.email import Email
from app.models.folder import Folder


def get_email(db: Session, email_id: int) -> Email | None:
    return db.get(Email, email_id)


def list_emails_in_folder(
    db: Session, folder_id: int, limit: int = 50, offset: int = 0
) -> list[Email]:
    return (
        db.query(Email)
        .filter(Email.folder_id == folder_id)
        .order_by(Email.date.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def mark_read(db: Session, email_id: int, read: bool = True) -> Email | None:
    email_obj = db.get(Email, email_id)
    if not email_obj:
        return None
    email_obj.read_status = read
    db.commit()
    db.refresh(email_obj)
    return email_obj


def search_emails(
    db: Session, account_id: int, query: str, limit: int = 50
) -> list[Email]:
    pattern = f"%{query}%"
    return (
        db.query(Email)
        .filter(
            Email.account_id == account_id,
            (Email.subject.ilike(pattern))
            | (Email.sender.ilike(pattern))
            | (Email.content.ilike(pattern)),
        )
        .order_by(Email.date.desc())
        .limit(limit)
        .all()
    )


def toggle_star(db: Session, email_id: int) -> Email | None:
    email_obj = db.get(Email, email_id)
    if not email_obj:
        return None
    email_obj.starred = not email_obj.starred
    db.commit()
    db.refresh(email_obj)
    return email_obj


def delete_email(db: Session, email_id: int) -> bool:
    email_obj = db.get(Email, email_id)
    if not email_obj:
        return False
    db.delete(email_obj)
    db.commit()
    return True


def get_thread(db: Session, thread_id: str, account_id: int) -> list[Email]:
    """Get all emails in a thread, ordered by date."""
    return (
        db.query(Email)
        .filter(Email.thread_id == thread_id, Email.account_id == account_id)
        .order_by(Email.date.asc())
        .all()
    )


def get_folder_counts(db: Session, folder_id: int) -> tuple[int, int]:
    """Returns (unread_count, total_count)."""
    total = db.query(func.count(Email.id)).filter(Email.folder_id == folder_id).scalar() or 0
    unread = (
        db.query(func.count(Email.id))
        .filter(Email.folder_id == folder_id, Email.read_status == False)
        .scalar()
        or 0
    )
    return unread, total
