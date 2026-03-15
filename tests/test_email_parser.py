from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.email_parser import parse_email_message, decode_email_header


def _make_email(text_body="Hello", html_body=None, subject="Test", sender="a@b.com"):
    msg = MIMEMultipart("alternative")
    msg["From"] = sender
    msg["To"] = "to@b.com"
    msg["Subject"] = subject
    msg["Date"] = "Mon, 15 Mar 2026 10:00:00 +0000"
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    if html_body:
        msg.attach(MIMEText(html_body, "html", "utf-8"))
    return msg


def test_parse_text_only():
    msg = _make_email("Plain text body")
    parsed = parse_email_message(msg)
    assert parsed.content == "Plain text body"
    assert parsed.html_content == ""
    assert parsed.sender == "a@b.com"
    assert parsed.subject == "Test"


def test_parse_html_email():
    msg = _make_email("text fallback", "<h1>Hello</h1>")
    parsed = parse_email_message(msg)
    assert parsed.content == "text fallback"
    assert "<h1>Hello</h1>" in parsed.html_content


def test_decode_header_plain():
    assert decode_email_header("Hello World") == "Hello World"


def test_decode_header_empty():
    assert decode_email_header("") == ""
    assert decode_email_header(None) == ""


def test_no_attachments():
    msg = _make_email("body")
    parsed = parse_email_message(msg)
    assert not parsed.has_attachments
    assert parsed.attachments == []
