def test_register(anon_client):
    resp = anon_client.post("/api/auth/register", json={
        "username": "newuser",
        "email": "new@test.com",
        "password": "pass123",
    })
    assert resp.status_code == 201
    assert resp.json()["username"] == "newuser"


def test_login(anon_client, test_user):
    resp = anon_client.post("/api/auth/login", json={
        "username": "testuser",
        "password": "testpass",
    })
    assert resp.status_code == 200
    assert resp.json()["username"] == "testuser"


def test_login_wrong_password(anon_client, test_user):
    resp = anon_client.post("/api/auth/login", json={
        "username": "testuser",
        "password": "wrong",
    })
    assert resp.status_code == 401


def test_protected_route_without_auth(anon_client):
    resp = anon_client.get("/api/accounts")
    assert resp.status_code == 401


def test_logout(client):
    resp = client.post("/api/auth/logout")
    assert resp.status_code == 200
    # After logout, should be 401
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_page_redirect_to_login(anon_client):
    resp = anon_client.get("/", follow_redirects=False)
    assert resp.status_code == 303
    assert "/login" in resp.headers["location"]
