# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Personal Life OS — web-based email client with task management, calendar, attachment rules engine, and AI assistant.

## Commands

```bash
# Run dev server
uvicorn app.main:app --reload --port 9000

# Run all tests
python3 -m pytest tests/ -v

# Run single test
python3 -m pytest tests/test_accounts.py::test_create_account -v

# Alembic migrations
PYTHONPATH=. alembic revision --autogenerate -m "description"
PYTHONPATH=. alembic upgrade head

# Docker
docker compose up --build
```

## Architecture

**Stack:** FastAPI + SQLAlchemy (SQLite/PostgreSQL) + Jinja2 + vanilla JS

**Layers:**
- `app/api/` — FastAPI routers (accounts, auth, calendar, emails, export, folders, labels, rules, subtasks, sync, tasks, user_settings, ws)
- `app/schemas/` — Pydantic request/response models
- `app/services/` — Business logic (account, auth, email, sync, rule, task, calendar, smtp, AI)
- `app/services/calendar/` — Provider abstraction (Google, CalDAV, iCal)
- `app/core/` — Utilities (crypto, imap_config, smtp_config, validators, email_parser, file_utils, auth)
- `app/models/` — SQLAlchemy ORM (User, Account, Folder, Email, Attachment, Rule, Task, Subtask, Label, CalendarAccount, CalendarEvent)
- `app/background/` — Scheduler (auto-sync) + sync worker
- `app/web/pages.py` — Jinja2 page routes
- `app/templates/` — HTML templates (base with sidebar, login, register, index, emails, tasks, rules, calendar, settings, error)

**Key patterns:**
- Session-based auth (SessionMiddleware + bcrypt), rate limiting (slowapi 200/min)
- IMAP sync in thread pool with SSE progress streaming
- Calendar provider abstraction: Google (OAuth2), CalDAV (login/pwd), iCal (.ics import/export)
- Tasks with deadlines appear as virtual events on calendar
- Subtasks/checklists with progress bars on kanban cards
- Email labels (many-to-many), star/flag, threading, conversation view
- Rules engine: first matching rule wins (AND on sender+subject wildcards)
- AI module (`ai_service.py`) — Claude API with heuristic fallback (AI_ENABLED=true to activate)
- Passwords/tokens encrypted with Fernet
- HTML emails rendered in sandboxed iframe
- Global search in topbar (debounced, across all accounts)
- Auto-sync scheduler (configurable SYNC_INTERVAL_MINUTES)
- Dark/light theme toggle (localStorage)
- WebSocket notifications (/ws/notifications)
- Keyboard shortcuts (/ = search, c = compose, g+d/t/l = navigate, ? = help)
- Bulk email actions (mark read/unread, star, delete)
- Data export (tasks CSV/JSON, emails JSON)
- `TESTING=1` env var disables scheduler and create_all in tests

**DB models (11):** User, Account, Folder, Email, Attachment, Rule, Task, Subtask, Label (+email_labels), CalendarAccount, CalendarEvent

**Docker:** `docker compose up` runs PostgreSQL + app with Alembic migrations

## TODO — what's left to implement

### High Priority
- [ ] **OAuth2 for Gmail/Outlook** — currently only app passwords work for IMAP/SMTP. Google OAuth flow is scaffolded (`google_provider.py`) but needs `GOOGLE_CLIENT_ID`/`SECRET` configured and tested end-to-end
- [ ] **CalDAV provider testing** — `caldav_provider.py` is implemented but not tested with real servers (Nextcloud, iCloud, Yandex)
- [ ] **Calendar sync** — `POST /api/calendar/sync` needs to call providers' `list_events()` and upsert into DB. Currently events are only created locally or via .ics import
- [ ] **Alembic migrations for new models** — Label, Subtask, Attachment models added after initial migration. Need `alembic revision --autogenerate` for them
- [ ] **GitHub Actions CI** — `.github/workflows/ci.yml` exists locally but was excluded from push (token lacked `workflow` scope). Add it via GitHub UI or push with proper token

### Medium Priority
- [ ] **Rich text compose** — currently plain text only. Add contenteditable or TinyMCE to compose modal
- [ ] **Email drag to folders** — move emails between IMAP folders
- [ ] **Label UI in email preview** — API exists (`/api/labels`), but UI for adding/showing labels on emails not implemented yet
- [ ] **Notification preferences** — settings page for enabling/disabling browser notifications, configuring reminder intervals
- [ ] **Google Calendar OAuth callback** — `GET /api/calendar/google/callback` not implemented yet, only `auth-url` endpoint exists
- [ ] **Attachment preview** — inline preview for images/PDFs in email preview panel
- [ ] **Email pagination in conversation view** — long threads could be paginated

### Low Priority / Polish
- [ ] **Undo actions** — undo delete, undo send (delayed send with cancel)
- [ ] **Email templates** — saved reply templates for quick responses
- [ ] **Task tags/labels** — similar to email labels but for tasks
- [ ] **Task time tracking** — track time spent on tasks
- [ ] **Dashboard customization** — drag & rearrange widgets
- [ ] **Print view** for emails
- [ ] **Import contacts** — extract contacts from emails
- [ ] **Compact/comfortable density toggle** for email list
- [ ] **Offline support** — service worker for basic offline access
- [ ] **i18n** — Russian/English language toggle (currently mixed)
- [ ] **Test coverage >80%** — currently 47 tests, need more integration tests for calendar sync, SMTP, attachment download, WebSocket
