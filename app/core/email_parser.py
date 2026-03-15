"""Email MIME parsing: headers, content, attachment extraction."""

import logging
from dataclasses import dataclass, field
from email.header import decode_header
from email.message import Message

from app.core.validators import sanitize_filename

logger = logging.getLogger(__name__)


@dataclass
class AttachmentInfo:
    filename: str
    content_type: str
    data: bytes
    size: int


@dataclass
class ParsedEmail:
    sender: str = ""
    recipient: str = ""
    subject: str = ""
    date: str = ""
    content: str = ""
    html_content: str = ""
    message_id: str = ""
    in_reply_to: str = ""
    has_attachments: bool = False
    attachments: list[AttachmentInfo] = field(default_factory=list)


def decode_email_header(header_value: str) -> str:
    if not header_value:
        return ""
    try:
        parts = decode_header(header_value)
        decoded_parts = []
        for data, charset in parts:
            if isinstance(data, bytes):
                charset = charset or "utf-8"
                try:
                    decoded_parts.append(data.decode(charset))
                except (UnicodeDecodeError, LookupError):
                    decoded_parts.append(data.decode("utf-8", errors="replace"))
            else:
                decoded_parts.append(data)
        return " ".join(decoded_parts)
    except Exception:
        return str(header_value)


def parse_email_message(msg: Message) -> ParsedEmail:
    result = ParsedEmail()

    result.sender = decode_email_header(msg.get("From", ""))
    result.recipient = decode_email_header(msg.get("To", ""))
    result.subject = decode_email_header(msg.get("Subject", ""))
    result.date = msg.get("Date", "")
    result.message_id = msg.get("Message-ID", "") or ""
    result.in_reply_to = msg.get("In-Reply-To", "") or ""

    for part in msg.walk():
        content_type = part.get_content_type()
        content_disposition = str(part.get("Content-Disposition", ""))

        if "attachment" in content_disposition:
            filename = part.get_filename()
            if filename:
                filename = decode_email_header(filename)
                filename = sanitize_filename(filename)
                data = part.get_payload(decode=True)
                if data:
                    result.attachments.append(
                        AttachmentInfo(
                            filename=filename,
                            content_type=content_type,
                            data=data,
                            size=len(data),
                        )
                    )
            continue

        if content_type == "text/plain" and not result.content:
            payload = part.get_payload(decode=True)
            if payload:
                charset = part.get_content_charset() or "utf-8"
                try:
                    result.content = payload.decode(charset)
                except (UnicodeDecodeError, LookupError):
                    result.content = payload.decode("utf-8", errors="replace")

        if content_type == "text/html" and not result.html_content:
            payload = part.get_payload(decode=True)
            if payload:
                charset = part.get_content_charset() or "utf-8"
                try:
                    result.html_content = payload.decode(charset)
                except (UnicodeDecodeError, LookupError):
                    result.html_content = payload.decode("utf-8", errors="replace")

    result.has_attachments = len(result.attachments) > 0
    return result
