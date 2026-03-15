"""IMAP server lookup for popular email providers."""

IMAP_SERVERS = {
    # Microsoft
    "hotmail.com": "outlook.office365.com",
    "outlook.com": "outlook.office365.com",
    "live.com": "outlook.office365.com",
    "msn.com": "outlook.office365.com",
    # Google
    "gmail.com": "imap.gmail.com",
    "googlemail.com": "imap.gmail.com",
    # Mail.ru Group
    "mail.ru": "imap.mail.ru",
    "inbox.ru": "imap.mail.ru",
    "bk.ru": "imap.mail.ru",
    "list.ru": "imap.mail.ru",
    # Yandex
    "yandex.ru": "imap.yandex.ru",
    "yandex.com": "imap.yandex.com",
    "ya.ru": "imap.yandex.ru",
    # Yahoo
    "yahoo.com": "imap.mail.yahoo.com",
    "yahoo.co.uk": "imap.mail.yahoo.com",
    # AOL
    "aol.com": "imap.aol.com",
    # iCloud
    "icloud.com": "imap.mail.me.com",
    "me.com": "imap.mail.me.com",
    # Rambler
    "rambler.ru": "imap.rambler.ru",
}

IMAP_PORT = 993


def get_imap_server(email: str) -> str | None:
    if "@" not in email:
        return None
    domain = email.split("@")[-1].lower()
    return IMAP_SERVERS.get(domain)


def suggest_imap_server(email: str) -> str:
    server = get_imap_server(email)
    if server:
        return server
    domain = email.split("@")[-1].lower()
    return f"imap.{domain}"
