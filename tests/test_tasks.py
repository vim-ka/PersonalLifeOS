from app.services.ai_service import extract_task_hints


def test_extract_urgent_priority():
    hints = extract_task_hints("СРОЧНО: отправить отчёт", "")
    assert hints.suggested_priority == "urgent"


def test_extract_deadline():
    hints = extract_task_hints(
        "Отчёт", "Пожалуйста, подготовьте до 25.03.2026 отчёт"
    )
    assert hints.suggested_deadline is not None
    assert hints.suggested_deadline.day == 25
    assert hints.suggested_deadline.month == 3


def test_clean_re_prefix():
    hints = extract_task_hints("Re: Fwd: Important meeting", "")
    assert not hints.suggested_title.lower().startswith("re:")


def test_create_task(client):
    resp = client.post("/api/tasks", json={
        "title": "Test task",
        "priority": "high",
    })
    assert resp.status_code == 201
    assert resp.json()["title"] == "Test task"
    assert resp.json()["priority"] == "high"


def test_list_filter_tasks(client):
    client.post("/api/tasks", json={"title": "Open task"})
    client.post("/api/tasks", json={"title": "Done task", "status": "done"})
    resp = client.get("/api/tasks", params={"status": "open"})
    assert len(resp.json()) == 1
    assert resp.json()[0]["title"] == "Open task"
