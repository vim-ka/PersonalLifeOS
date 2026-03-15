"""Email sync orchestration: folders and incremental email download."""

import logging
import threading
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

import os

from app.config import settings
from app.core.validators import sanitize_filename
from app.database import SessionLocal
from app.models.account import Account
from app.models.attachment import Attachment
from app.models.email import Email
from app.models.folder import Folder
from app.core.crypto import decrypt_password
from app.core.email_parser import parse_email_message
from app.services import imap_service, rule_service

logger = logging.getLogger(__name__)


@dataclass
class SyncState:
    status: str = "idle"
    progress: float = 0.0
    current_folder: str = ""
    emails_processed: int = 0
    errors: list[str] = field(default_factory=list)


_sync_states: dict[int, SyncState] = {}
_sync_lock = threading.Lock()


def get_sync_status(account_id: int) -> SyncState:
    with _sync_lock:
        return _sync_states.get(account_id, SyncState())


def _set_sync_state(account_id: int, **kwargs) -> None:
    with _sync_lock:
        if account_id not in _sync_states:
            _sync_states[account_id] = SyncState()
        for k, v in kwargs.items():
            setattr(_sync_states[account_id], k, v)


def sync_account_folders(db: Session, account: Account) -> list[Folder]:
    password = decrypt_password(account.password)
    mail = imap_service.connect(account.email, password, account.imap_server)
    try:
        imap_folders = imap_service.list_folders(mail)

        # Remove old folders for this account
        db.query(Folder).filter(Folder.account_id == account.id).delete()
        db.flush()

        db_folders = []
        for fi in imap_folders:
            folder = Folder(
                folder_name=fi.name,
                imap_path=fi.imap_path,
                account_id=account.id,
            )
            db.add(folder)
            db_folders.append(folder)

        db.commit()
        return db_folders
    finally:
        imap_service.disconnect(mail)


def sync_folder_emails(
    db: Session, account: Account, folder: Folder
) -> int:
    password = decrypt_password(account.password)
    mail = imap_service.connect(account.email, password, account.imap_server)
    try:
        server_uids = imap_service.fetch_email_uids(mail, folder.imap_path)
        if not server_uids:
            return 0

        local_uids = {
            row[0]
            for row in db.query(Email.uid)
            .filter(Email.folder_id == folder.id, Email.account_id == account.id)
            .all()
        }

        new_uids = server_uids - local_uids
        if not new_uids:
            return 0

        rules = rule_service.get_rules(db, account.id)
        count = 0

        for uid in new_uids:
            try:
                msg = imap_service.fetch_email_by_uid(mail, uid)
                if not msg:
                    continue

                parsed = parse_email_message(msg)

                # Thread ID: use in_reply_to's message_id, or own message_id
                thread_id = parsed.in_reply_to.strip("<> ") if parsed.in_reply_to else None
                if not thread_id and parsed.message_id:
                    thread_id = parsed.message_id.strip("<> ")

                email_obj = Email(
                    uid=uid,
                    folder_id=folder.id,
                    account_id=account.id,
                    date=parsed.date,
                    sender=parsed.sender,
                    recipient=parsed.recipient,
                    subject=parsed.subject,
                    content=parsed.content,
                    html_content=parsed.html_content or None,
                    message_id=parsed.message_id or None,
                    in_reply_to=parsed.in_reply_to or None,
                    thread_id=thread_id,
                    has_attachments=parsed.has_attachments,
                )
                db.add(email_obj)

                # Save attachment records + apply rules
                if parsed.attachments:
                    db.flush()  # get email_obj.id
                    matched_rule = rule_service.find_matching_rule(
                        rules, parsed.sender, parsed.subject or ""
                    )
                    for att in parsed.attachments:
                        # Save file to default directory
                        save_dir = settings.SAVE_DIRECTORY
                        os.makedirs(save_dir, exist_ok=True)
                        safe_name = sanitize_filename(att.filename)
                        file_path = os.path.join(save_dir, safe_name)
                        with open(file_path, "wb") as f:
                            f.write(att.data)

                        db.add(Attachment(
                            email_id=email_obj.id,
                            filename=att.filename,
                            content_type=att.content_type,
                            size=att.size,
                            file_path=file_path,
                        ))

                        # Also apply rule if matched
                        if matched_rule:
                            rule_service.process_attachment(
                                db, matched_rule, att, parsed.date
                            )

                db.commit()
                count += 1
            except Exception as e:
                db.rollback()
                logger.error("Error processing UID %s: %s", uid, e)

        return count
    finally:
        imap_service.disconnect(mail)


def sync_account_full(account_id: int) -> None:
    _set_sync_state(account_id, status="running", progress=0.0, errors=[])
    db = SessionLocal()
    try:
        account = db.get(Account, account_id)
        if not account:
            _set_sync_state(account_id, status="error", errors=["Account not found"])
            return

        _set_sync_state(account_id, current_folder="Loading folders...")
        folders = sync_account_folders(db, account)

        total = len(folders)
        total_emails = 0

        for i, folder in enumerate(folders):
            _set_sync_state(
                account_id,
                current_folder=folder.folder_name,
                progress=(i / total) * 100 if total else 0,
            )
            try:
                count = sync_folder_emails(db, account, folder)
                total_emails += count
            except Exception as e:
                logger.error("Error syncing folder %s: %s", folder.folder_name, e)
                state = get_sync_status(account_id)
                state.errors.append(f"{folder.folder_name}: {e}")

        _set_sync_state(
            account_id,
            status="done",
            progress=100.0,
            emails_processed=total_emails,
        )
        logger.info(
            "Sync complete for %s: %d new emails", account.email, total_emails
        )
    except Exception as e:
        logger.error("Sync failed for account %d: %s", account_id, e)
        _set_sync_state(account_id, status="error", errors=[str(e)])
    finally:
        db.close()
