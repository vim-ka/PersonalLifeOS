"""IMAP connection and email fetching — pure IMAP operations, no DB."""

import email
import imaplib
import logging
from dataclasses import dataclass
from email.message import Message

from imapclient import imap_utf7

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class FolderInfo:
    name: str
    imap_path: str
    delimiter: str
    flags: str


def connect(email_addr: str, password: str, server: str) -> imaplib.IMAP4_SSL:
    mail = imaplib.IMAP4_SSL(server, timeout=settings.IMAP_TIMEOUT)
    mail.login(email_addr, password)
    logger.info("IMAP connected: %s@%s", email_addr, server)
    return mail


def list_folders(mail: imaplib.IMAP4_SSL) -> list[FolderInfo]:
    status, folder_data = mail.list()
    if status != "OK":
        return []

    folders = []
    for item in folder_data:
        if isinstance(item, bytes):
            line = item.decode("utf-8", errors="replace")
        else:
            line = str(item)

        # Parse IMAP LIST response: (flags) "delimiter" "name"
        import re
        match = re.match(r'\(([^)]*)\)\s+"([^"]+)"\s+"?([^"]+)"?', line)
        if not match:
            match = re.match(r'\(([^)]*)\)\s+(\S+)\s+"?([^"]+)"?', line)
        if not match:
            continue

        flags, delimiter, raw_name = match.groups()
        raw_name = raw_name.strip('"').strip()

        # Decode UTF-7 folder names
        try:
            name = imap_utf7.decode(raw_name.encode())
        except Exception:
            name = raw_name

        folders.append(FolderInfo(
            name=name,
            imap_path=raw_name,
            delimiter=delimiter,
            flags=flags,
        ))

    return folders


def fetch_email_uids(
    mail: imaplib.IMAP4_SSL, folder_path: str
) -> set[str]:
    try:
        encoded_path = imap_utf7.encode(folder_path)
        if isinstance(encoded_path, bytes):
            encoded_path = encoded_path.decode("ascii")
    except Exception:
        encoded_path = folder_path

    status, _ = mail.select(f'"{encoded_path}"', readonly=True)
    if status != "OK":
        logger.warning("Cannot select folder: %s", folder_path)
        return set()

    status, data = mail.uid("search", None, "ALL")
    if status != "OK" or not data[0]:
        return set()

    return set(data[0].decode().split())


def fetch_email_by_uid(
    mail: imaplib.IMAP4_SSL, uid: str
) -> Message | None:
    status, data = mail.uid("fetch", uid, "(RFC822)")
    if status != "OK" or not data or not data[0]:
        return None
    raw_email = data[0][1]
    return email.message_from_bytes(raw_email)


def disconnect(mail: imaplib.IMAP4_SSL) -> None:
    try:
        mail.close()
    except Exception:
        pass
    try:
        mail.logout()
    except Exception:
        pass
