"""Rules engine: CRUD, matching, attachment processing."""

import logging
import os

from sqlalchemy.orm import Session

from app.config import settings
from app.core.file_utils import (
    apply_filename_template,
    get_date_folder_name,
    get_unique_filename,
    match_wildcard,
)
from app.core.validators import sanitize_filename
from app.core.email_parser import AttachmentInfo
from app.models.rule import Rule
from app.schemas.rule import RuleCreate, RuleUpdate

logger = logging.getLogger(__name__)


def create_rule(db: Session, account_id: int, data: RuleCreate) -> Rule:
    rule = Rule(account_id=account_id, **data.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def get_rules(db: Session, account_id: int) -> list[Rule]:
    return db.query(Rule).filter(Rule.account_id == account_id).all()


def update_rule(db: Session, rule_id: int, data: RuleUpdate) -> Rule | None:
    rule = db.get(Rule, rule_id)
    if not rule:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    db.commit()
    db.refresh(rule)
    return rule


def delete_rule(db: Session, rule_id: int) -> bool:
    rule = db.get(Rule, rule_id)
    if not rule:
        return False
    db.delete(rule)
    db.commit()
    return True


def find_matching_rule(rules: list[Rule], sender: str, subject: str) -> Rule | None:
    for rule in rules:
        sender_match = match_wildcard(rule.sender_filter, sender)
        subject_match = match_wildcard(rule.subject_filter, subject)
        if sender_match and subject_match:
            return rule
    return None


def process_attachment(
    db: Session,
    rule: Rule,
    attachment: AttachmentInfo,
    email_date: str,
) -> str | None:
    max_size = settings.MAX_ATTACHMENT_SIZE_MB * 1024 * 1024
    if attachment.size > max_size:
        logger.warning(
            "Attachment too large (%d MB): %s",
            attachment.size // (1024 * 1024),
            attachment.filename,
        )
        return None

    save_dir = rule.save_path
    if rule.use_date_folder:
        date_folder = get_date_folder_name(email_date)
        save_dir = os.path.join(save_dir, date_folder)

    os.makedirs(save_dir, exist_ok=True)

    filename = attachment.filename
    if rule.filename_template:
        filename = apply_filename_template(
            rule.filename_template, email_date, filename
        )
    filename = sanitize_filename(filename)
    filename = get_unique_filename(save_dir, filename)

    filepath = os.path.join(save_dir, filename)
    with open(filepath, "wb") as f:
        f.write(attachment.data)

    rule.files_count += 1
    db.commit()

    logger.info("Saved attachment: %s (rule: %s)", filepath, rule.name)
    return filepath
