"""Account CRUD with password encryption."""

import logging

from sqlalchemy.orm import Session

from app.core.crypto import decrypt_password, encrypt_password
from app.core.imap_config import suggest_imap_server
from app.models.account import Account
from app.schemas.account import AccountCreate, AccountUpdate

logger = logging.getLogger(__name__)


def create_account(db: Session, data: AccountCreate, user_id: int) -> Account:
    imap_server = data.imap_server or suggest_imap_server(data.email)
    account = Account(
        email=data.email,
        imap_server=imap_server,
        password=encrypt_password(data.password),
        user_id=user_id,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    logger.info("Account created: %s", account.email)
    return account


def get_account(db: Session, account_id: int) -> Account | None:
    return db.get(Account, account_id)


def get_account_password(account: Account) -> str:
    return decrypt_password(account.password)


def list_accounts(db: Session, user_id: int) -> list[Account]:
    return db.query(Account).filter(Account.user_id == user_id).all()


def update_account(db: Session, account_id: int, data: AccountUpdate) -> Account | None:
    account = db.get(Account, account_id)
    if not account:
        return None
    if data.email is not None:
        account.email = data.email
    if data.imap_server is not None:
        account.imap_server = data.imap_server
    if data.password is not None:
        account.password = encrypt_password(data.password)
    db.commit()
    db.refresh(account)
    return account


def delete_account(db: Session, account_id: int) -> bool:
    account = db.get(Account, account_id)
    if not account:
        return False
    db.delete(account)
    db.commit()
    return True
