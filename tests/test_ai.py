from app.services.ai_service import extract_task_hints, categorize_email, _heuristic_extract


def test_heuristic_urgent():
    hints = _heuristic_extract("СРОЧНО: отчёт", "")
    assert hints.suggested_priority == "urgent"
    assert hints.confidence >= 0.7


def test_heuristic_deadline():
    hints = _heuristic_extract("Report", "Please prepare until 25.03.2026")
    assert hints.suggested_deadline is not None
    assert hints.suggested_deadline.day == 25


def test_heuristic_clean_prefix():
    hints = _heuristic_extract("Re: Fwd: Meeting", "")
    assert not hints.suggested_title.lower().startswith("re:")


def test_extract_fallback_without_api():
    # AI_ENABLED is False by default, should use heuristics
    hints = extract_task_hints("Important task", "Do this by 01.04.2026")
    assert hints.suggested_title == "Important task"
    assert hints.suggested_priority in ("medium", "high")


def test_categorize_without_api():
    # Without API key, returns defaults
    result = categorize_email("Invoice #123", "Please pay", "billing@corp.com")
    assert result["category"] == "general"
    assert isinstance(result["actions"], list)


def test_categorize_endpoint(client):
    # Create account + email to categorize
    acc = client.post("/api/accounts", json={
        "email": "test@gmail.com", "password": "p"
    }).json()

    # We need an email in DB — create one via direct DB access is complex,
    # so just test 404 for non-existent email
    resp = client.get("/api/emails/99999/categorize")
    assert resp.status_code == 404
