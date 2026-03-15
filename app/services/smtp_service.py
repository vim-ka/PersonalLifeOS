"""SMTP email sending."""

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.smtp_config import get_smtp_server

logger = logging.getLogger(__name__)


def send_email(
    from_addr: str,
    password: str,
    to: str,
    subject: str,
    body: str,
    cc: str | None = None,
) -> bool:
    host, port = get_smtp_server(from_addr)

    msg = MIMEMultipart()
    msg["From"] = from_addr
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    recipients = [to]
    if cc:
        recipients.extend(addr.strip() for addr in cc.split(","))

    try:
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=30)
        else:
            server = smtplib.SMTP(host, port, timeout=30)
            server.starttls()

        server.login(from_addr, password)
        server.sendmail(from_addr, recipients, msg.as_string())
        server.quit()
        logger.info("Email sent from %s to %s", from_addr, to)
        return True
    except Exception as e:
        logger.error("SMTP send failed: %s", e)
        raise
