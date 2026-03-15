# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Personal Life OS — web-based email client with task management, calendar, attachment rules engine, and AI stub.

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
- `app/api/` — FastAPI routers (accounts, auth, calendar, emails, folders, rules, sync, tasks)
- `app/schemas/` — Pydantic request/response models
- `app/services/` — Business logic (account, auth, email, sync, rule, task, calendar, smtp, AI)
- `app/services/calendar/` — Provider abstraction (Google, CalDAV, iCal)
- `app/core/` — Utilities (crypto, imap_config, smtp_config, validators, email_parser, file_utils, auth)
- `app/models/` — SQLAlchemy ORM (User, Account, Folder, Email, Rule, Task, CalendarAccount, CalendarEvent)
- `app/background/` — Scheduler (auto-sync) + sync worker
- `app/web/pages.py` — Jinja2 page routes
- `app/templates/` — HTML templates (base with sidebar, login, register, index, emails, tasks, rules, calendar)

**Key patterns:**
- Session-based auth (SessionMiddleware + bcrypt)
- IMAP sync in thread pool with SSE progress streaming
- Calendar provider abstraction: Google (OAuth2), CalDAV (login/pwd), iCal (.ics import/export)
- Tasks with deadlines appear as virtual events on calendar
- Rules engine: first matching rule wins (AND on sender+subject wildcards)
- AI stub (`ai_service.py`) — heuristics now, LLM later
- Passwords/tokens encrypted with Fernet
- HTML emails rendered in sandboxed iframe
- Global search in topbar (debounced, across all accounts)
- Auto-sync scheduler (configurable interval)
- Dark/light theme toggle (localStorage)
- `TESTING=1` env var disables scheduler and create_all in tests

**DB:** User → Account → Folder → Email → Task; User → CalendarAccount → CalendarEvent; Account → Rule

**Docker:** `docker compose up` runs PostgreSQL + app with Alembic migrations
