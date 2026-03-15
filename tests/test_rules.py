from app.core.file_utils import apply_filename_template, get_date_folder_name, match_wildcard


def test_match_wildcard_sender():
    assert match_wildcard("*@gmail.com", "user@gmail.com")
    assert not match_wildcard("*@gmail.com", "user@yandex.ru")


def test_match_wildcard_empty():
    assert match_wildcard("", "anything")
    assert match_wildcard(None, "anything")


def test_filename_template():
    result = apply_filename_template(
        "Report_MMYY", "Mon, 15 Jan 2025 10:00:00 +0300", "original.xlsx"
    )
    assert result == "Report_0125.xlsx"


def test_date_folder_name():
    result = get_date_folder_name("Mon, 15 Jan 2025 10:00:00 +0300")
    assert result == "2501"


def test_create_and_list_rules(client):
    # Create account first
    resp = client.post("/api/accounts", json={
        "email": "test@gmail.com", "password": "p"
    })
    account_id = resp.json()["id"]

    resp = client.post(f"/api/accounts/{account_id}/rules", json={
        "name": "Test rule",
        "sender_filter": "*@example.com",
        "save_path": "/tmp/test",
    })
    assert resp.status_code == 201

    resp = client.get(f"/api/accounts/{account_id}/rules")
    assert len(resp.json()) == 1
    assert resp.json()[0]["name"] == "Test rule"
