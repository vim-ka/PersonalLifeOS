from datetime import datetime

from pydantic import BaseModel


class EmailResponse(BaseModel):
    id: int
    uid: str
    folder_id: int
    account_id: int
    date: str
    sender: str
    recipient: str
    subject: str | None
    content: str | None
    html_content: str | None = None
    message_id: str | None = None
    in_reply_to: str | None = None
    thread_id: str | None = None
    has_attachments: bool
    read_status: bool
    starred: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class EmailListResponse(BaseModel):
    id: int
    uid: str
    date: str
    sender: str
    subject: str | None
    has_attachments: bool
    read_status: bool
    starred: bool = False
    thread_id: str | None = None

    model_config = {"from_attributes": True}


class EmailSendRequest(BaseModel):
    account_id: int
    to: str
    cc: str | None = None
    subject: str
    body: str


class BulkActionRequest(BaseModel):
    email_ids: list[int]
    action: str  # "mark_read", "mark_unread", "star", "unstar", "delete"
