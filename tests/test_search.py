def test_search_requires_auth(anon_client):
    resp = anon_client.get("/api/emails/search", params={"q": "test"})
    assert resp.status_code == 401


def test_search_empty_result(client):
    resp = client.get("/api/emails/search", params={"q": "nonexistent"})
    assert resp.status_code == 200
    assert resp.json() == []
