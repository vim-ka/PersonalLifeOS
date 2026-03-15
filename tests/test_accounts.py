def test_create_account(client):
    resp = client.post("/api/accounts", json={
        "email": "test@gmail.com",
        "password": "secret123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "test@gmail.com"
    assert data["imap_server"] == "imap.gmail.com"
    assert "password" not in data


def test_list_accounts(client):
    client.post("/api/accounts", json={
        "email": "a@gmail.com", "password": "p"
    })
    client.post("/api/accounts", json={
        "email": "b@yandex.ru", "password": "p"
    })
    resp = client.get("/api/accounts")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_delete_account(client):
    resp = client.post("/api/accounts", json={
        "email": "del@gmail.com", "password": "p"
    })
    account_id = resp.json()["id"]
    resp = client.delete(f"/api/accounts/{account_id}")
    assert resp.status_code == 204
    resp = client.get(f"/api/accounts/{account_id}")
    assert resp.status_code == 404


def test_auto_detect_imap_server(client):
    resp = client.post("/api/accounts", json={
        "email": "user@mail.ru", "password": "p"
    })
    assert resp.json()["imap_server"] == "imap.mail.ru"


def test_invalid_email(client):
    resp = client.post("/api/accounts", json={
        "email": "not-an-email", "password": "p"
    })
    assert resp.status_code == 422
