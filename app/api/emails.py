import os

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.crypto import decrypt_password
from app.database import get_db
from app.models.attachment import Attachment
from app.models.user import User
from app.models.email import Email as EmailModel
from app.schemas.email import BulkActionRequest, EmailListResponse, EmailResponse, EmailSendRequest
from app.services import account_service, ai_service, email_service, smtp_service

router = APIRouter(prefix="/api", tags=["emails"])


@router.get(
    "/accounts/{account_id}/folders/{folder_id}/emails",
    response_model=list[EmailListResponse],
)
def list_emails(
    account_id: int,
    folder_id: int,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return email_service.list_emails_in_folder(db, folder_id, limit, offset)


@router.get("/emails/search", response_model=list[EmailListResponse])
def search_emails(
    q: str,
    account_id: int | None = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if account_id:
        return email_service.search_emails(db, account_id, q, limit)
    # Search across all user's accounts
    accounts = account_service.list_accounts(db, user.id)
    results = []
    for acc in accounts:
        results.extend(email_service.search_emails(db, acc.id, q, limit))
    results.sort(key=lambda e: e.date, reverse=True)
    return results[:limit]


@router.get("/emails/thread/{thread_id}", response_model=list[EmailResponse])
def get_thread(
    thread_id: str,
    account_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return email_service.get_thread(db, thread_id, account_id)


@router.get("/emails/{email_id}", response_model=EmailResponse)
def get_email(
    email_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    email_obj = email_service.get_email(db, email_id)
    if not email_obj:
        raise HTTPException(404, "Email not found")
    return email_obj


@router.put("/emails/{email_id}/star", response_model=EmailResponse)
def toggle_star(
    email_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    email_obj = email_service.toggle_star(db, email_id)
    if not email_obj:
        raise HTTPException(404, "Email not found")
    return email_obj


@router.delete("/emails/{email_id}", status_code=204)
def delete_email(
    email_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not email_service.delete_email(db, email_id):
        raise HTTPException(404, "Email not found")


@router.put("/emails/{email_id}/read", response_model=EmailResponse)
def mark_email_read(
    email_id: int,
    read: bool = True,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    email_obj = email_service.mark_read(db, email_id, read)
    if not email_obj:
        raise HTTPException(404, "Email not found")
    return email_obj


@router.post("/emails/send")
def send_email(
    data: EmailSendRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    account = account_service.get_account(db, data.account_id)
    if not account or account.user_id != user.id:
        raise HTTPException(404, "Account not found")

    password = decrypt_password(account.password)
    try:
        smtp_service.send_email(
            from_addr=account.email,
            password=password,
            to=data.to,
            subject=data.subject,
            body=data.body,
            cc=data.cc,
        )
    except Exception as e:
        raise HTTPException(500, f"Failed to send: {e}")

    return {"ok": True, "message": "Email sent"}


@router.post("/emails/bulk")
def bulk_action(
    data: BulkActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    emails = db.query(EmailModel).filter(EmailModel.id.in_(data.email_ids)).all()
    count = 0
    for email_obj in emails:
        if data.action == "mark_read":
            email_obj.read_status = True
        elif data.action == "mark_unread":
            email_obj.read_status = False
        elif data.action == "star":
            email_obj.starred = True
        elif data.action == "unstar":
            email_obj.starred = False
        elif data.action == "delete":
            db.delete(email_obj)
        count += 1
    db.commit()
    return {"ok": True, "affected": count}


@router.get("/emails/{email_id}/attachments")
def list_attachments(
    email_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    attachments = db.query(Attachment).filter(Attachment.email_id == email_id).all()
    return [
        {
            "id": a.id,
            "filename": a.filename,
            "content_type": a.content_type,
            "size": a.size,
        }
        for a in attachments
    ]


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    attachment = db.get(Attachment, attachment_id)
    if not attachment or not attachment.file_path:
        raise HTTPException(404, "Attachment not found")
    if not os.path.exists(attachment.file_path):
        raise HTTPException(404, "File not found on disk")
    return FileResponse(
        attachment.file_path,
        filename=attachment.filename,
        media_type=attachment.content_type,
    )


@router.get("/emails/{email_id}/categorize")
def categorize_email(
    email_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    email_obj = email_service.get_email(db, email_id)
    if not email_obj:
        raise HTTPException(404, "Email not found")
    return ai_service.categorize_email(
        email_obj.subject or "",
        email_obj.content or "",
        email_obj.sender,
    )
