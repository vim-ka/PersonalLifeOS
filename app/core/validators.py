"""Input validation utilities."""

import os
import re


def validate_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, email) is not None


def validate_imap_server(server: str) -> bool:
    if not server or len(server) < 3:
        return False
    pattern = r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, server) is not None


def validate_path(path: str) -> bool:
    if not path:
        return False
    try:
        if not os.path.exists(path):
            os.makedirs(path, exist_ok=True)
            return True
        return os.path.isdir(path) and os.access(path, os.W_OK)
    except (OSError, PermissionError):
        return False


def sanitize_filename(filename: str) -> str:
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, "_")
    max_length = 200
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        filename = name[: max_length - len(ext)] + ext
    return filename
