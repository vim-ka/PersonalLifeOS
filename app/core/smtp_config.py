"""SMTP server lookup for popular email providers."""

SMTP_SERVERS = {
    # Microsoft
    "hotmail.com": ("smtp.office365.com", 587),
    "outlook.com": ("smtp.office365.com", 587),
    "live.com": ("smtp.office365.com", 587),
    # Google
    "gmail.com": ("smtp.gmail.com", 587),
    "googlemail.com": ("smtp.gmail.com", 587),
    # Mail.ru
    "mail.ru": ("smtp.mail.ru", 465),
    "inbox.ru": ("smtp.mail.ru", 465),
    "bk.ru": ("smtp.mail.ru", 465),
    "list.ru": ("smtp.mail.ru", 465),
    # Yandex
    "yandex.ru": ("smtp.yandex.ru", 465),
    "yandex.com": ("smtp.yandex.com", 465),
    "ya.ru": ("smtp.yandex.ru", 465),
    # Yahoo
    "yahoo.com": ("smtp.mail.yahoo.com", 587),
    # iCloud
    "icloud.com": ("smtp.mail.me.com", 587),
    "me.com": ("smtp.mail.me.com", 587),
    # Rambler
    "rambler.ru": ("smtp.rambler.ru", 465),
}


def get_smtp_server(email: str) -> tuple[str, int]:
    domain = email.split("@")[-1].lower()
    if domain in SMTP_SERVERS:
        return SMTP_SERVERS[domain]
    return f"smtp.{domain}", 587
