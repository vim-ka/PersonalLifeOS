from app.services.calendar.ical_provider import parse_ics, generate_ics


def test_create_calendar_account(client):
    resp = client.post("/api/calendar/accounts", json={
        "name": "My Local Calendar",
        "provider_type": "ical",
        "color": "#4ecb71",
    })
    assert resp.status_code == 201
    assert resp.json()["name"] == "My Local Calendar"
    assert resp.json()["provider_type"] == "ical"


def test_list_calendar_accounts(client):
    client.post("/api/calendar/accounts", json={
        "name": "Cal 1", "provider_type": "ical"
    })
    client.post("/api/calendar/accounts", json={
        "name": "Cal 2", "provider_type": "ical"
    })
    resp = client.get("/api/calendar/accounts")
    assert len(resp.json()) == 2


def test_create_event(client):
    acc = client.post("/api/calendar/accounts", json={
        "name": "Test", "provider_type": "ical"
    }).json()

    resp = client.post("/api/calendar/events", json={
        "calendar_account_id": acc["id"],
        "title": "Meeting",
        "start_time": "2026-03-20T10:00:00",
        "end_time": "2026-03-20T11:00:00",
    })
    assert resp.status_code == 201
    assert resp.json()["title"] == "Meeting"


def test_get_events_in_range(client):
    acc = client.post("/api/calendar/accounts", json={
        "name": "Test", "provider_type": "ical"
    }).json()

    client.post("/api/calendar/events", json={
        "calendar_account_id": acc["id"],
        "title": "March Event",
        "start_time": "2026-03-15T10:00:00",
    })
    client.post("/api/calendar/events", json={
        "calendar_account_id": acc["id"],
        "title": "April Event",
        "start_time": "2026-04-15T10:00:00",
    })

    resp = client.get("/api/calendar/events", params={
        "start": "2026-03-01", "end": "2026-04-01"
    })
    events = resp.json()
    titles = [e["title"] for e in events]
    assert "March Event" in titles
    assert "April Event" not in titles


def test_tasks_appear_in_calendar(client):
    # Create a task with deadline
    client.post("/api/tasks", json={
        "title": "Deadline task",
        "deadline": "2026-03-20T00:00:00",
        "priority": "high",
    })

    resp = client.get("/api/calendar/events", params={
        "start": "2026-03-01", "end": "2026-04-01"
    })
    events = resp.json()
    task_events = [e for e in events if e["type"] == "task"]
    assert len(task_events) == 1
    assert task_events[0]["title"] == "Deadline task"


def test_parse_ics():
    ics_data = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
SUMMARY:Test Event
DTSTART:20260315T100000
DTEND:20260315T110000
UID:test-uid-123
END:VEVENT
END:VCALENDAR"""
    events = parse_ics(ics_data)
    assert len(events) == 1
    assert events[0]["title"] == "Test Event"
    assert events[0]["source_id"] == "test-uid-123"


def test_generate_ics():
    events = [{
        "title": "Test",
        "start_time": __import__("datetime").datetime(2026, 3, 15, 10, 0),
        "end_time": __import__("datetime").datetime(2026, 3, 15, 11, 0),
        "description": "A test event",
        "location": None,
        "source_id": "uid-1",
    }]
    ics = generate_ics(events)
    assert b"Test" in ics
    assert b"VCALENDAR" in ics


def test_delete_event(client):
    acc = client.post("/api/calendar/accounts", json={
        "name": "Test", "provider_type": "ical"
    }).json()

    ev = client.post("/api/calendar/events", json={
        "calendar_account_id": acc["id"],
        "title": "To Delete",
        "start_time": "2026-03-20T10:00:00",
    }).json()

    resp = client.delete(f"/api/calendar/events/{ev['id']}")
    assert resp.status_code == 204
