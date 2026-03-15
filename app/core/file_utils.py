"""File naming utilities: templates, unique names, date folders."""

import fnmatch
import os
from datetime import datetime


DATE_FORMATS = [
    "%a, %d %b %Y %H:%M:%S %z",
    "%a, %d %b %Y %H:%M:%S %Z",
    "%d %b %Y %H:%M:%S %z",
    "%a, %d %b %Y %H:%M:%S",
]


def parse_email_date(date_str: str) -> datetime:
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except (ValueError, TypeError):
            continue
    return datetime.now()


def apply_filename_template(
    template: str, email_date_str: str, original_filename: str
) -> str:
    if not template:
        return original_filename
    date_obj = parse_email_date(email_date_str)
    _, ext = os.path.splitext(original_filename)
    result = template
    result = result.replace("YYYY", date_obj.strftime("%Y"))
    result = result.replace("YY", date_obj.strftime("%y"))
    result = result.replace("MM", date_obj.strftime("%m"))
    result = result.replace("DD", date_obj.strftime("%d"))
    return result + ext


def get_unique_filename(directory: str, filename: str) -> str:
    if not os.path.exists(os.path.join(directory, filename)):
        return filename
    name, ext = os.path.splitext(filename)
    counter = 1
    while counter <= 1000:
        new_filename = f"{name}({counter}){ext}"
        if not os.path.exists(os.path.join(directory, new_filename)):
            return new_filename
        counter += 1
    return f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"


def get_date_folder_name(email_date_str: str) -> str:
    date_obj = parse_email_date(email_date_str)
    return date_obj.strftime("%y%m")


def match_wildcard(pattern: str, text: str) -> bool:
    if not pattern:
        return True
    return fnmatch.fnmatch(text.lower(), pattern.lower())
