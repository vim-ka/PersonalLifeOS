from datetime import datetime

from pydantic import BaseModel, field_validator

from app.core.validators import validate_email, validate_imap_server


class AccountCreate(BaseModel):
    email: str
    password: str
    imap_server: str | None = None

    @field_validator("email")
    @classmethod
    def email_must_be_valid(cls, v: str) -> str:
        if not validate_email(v):
            raise ValueError("Invalid email format")
        return v

    @field_validator("imap_server")
    @classmethod
    def server_must_be_valid(cls, v: str | None) -> str | None:
        if v and not validate_imap_server(v):
            raise ValueError("Invalid IMAP server format")
        return v


class AccountUpdate(BaseModel):
    email: str | None = None
    password: str | None = None
    imap_server: str | None = None


class AccountResponse(BaseModel):
    id: int
    email: str
    imap_server: str
    created_at: datetime

    model_config = {"from_attributes": True}
