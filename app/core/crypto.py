"""Password encryption and decryption using Fernet."""

import logging
import os

from cryptography.fernet import Fernet

from app.config import settings

logger = logging.getLogger(__name__)


def get_or_create_key() -> bytes:
    key_file = settings.SECRET_KEY_FILE
    if os.path.exists(key_file):
        with open(key_file, "rb") as f:
            return f.read()
    key = Fernet.generate_key()
    with open(key_file, "wb") as f:
        f.write(key)
    logger.info("Created new encryption key")
    return key


def encrypt_password(password: str) -> str:
    if not password:
        return ""
    key = get_or_create_key()
    f = Fernet(key)
    return f.encrypt(password.encode()).decode()


def decrypt_password(encrypted_password: str) -> str:
    if not encrypted_password:
        return ""
    try:
        key = get_or_create_key()
        f = Fernet(key)
        return f.decrypt(encrypted_password.encode()).decode()
    except Exception:
        logger.warning("Password not encrypted, returning as-is (migration)")
        return encrypted_password
