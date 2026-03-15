from app.core.smtp_config import get_smtp_server


def test_gmail_smtp():
    host, port = get_smtp_server("user@gmail.com")
    assert host == "smtp.gmail.com"
    assert port == 587


def test_mailru_smtp():
    host, port = get_smtp_server("user@mail.ru")
    assert host == "smtp.mail.ru"
    assert port == 465


def test_yandex_smtp():
    host, port = get_smtp_server("user@yandex.ru")
    assert host == "smtp.yandex.ru"
    assert port == 465


def test_unknown_smtp():
    host, port = get_smtp_server("user@custom.org")
    assert host == "smtp.custom.org"
    assert port == 587


def test_send_endpoint_requires_auth(anon_client):
    resp = anon_client.post("/api/emails/send", json={
        "account_id": 1, "to": "x@x.com", "subject": "hi", "body": "test"
    })
    assert resp.status_code == 401
