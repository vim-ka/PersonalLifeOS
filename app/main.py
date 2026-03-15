import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.sessions import SessionMiddleware

from app.api import accounts, auth, calendar, emails, export, folders, labels, rules, subtasks, user_settings, sync, tasks, ws
from app.config import settings
from app.core.auth import LoginRequired
from app.core.logging import setup_logging
from app.database import Base, engine
from app.web import pages

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TESTING = os.environ.get("TESTING", "").lower() in ("1", "true")

limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    if not TESTING:
        Base.metadata.create_all(bind=engine)
        from app.background.scheduler import start_scheduler, stop_scheduler
        start_scheduler()
    yield
    if not TESTING:
        from app.background.scheduler import stop_scheduler
        stop_scheduler()


app = FastAPI(title="Personal Life OS", version="0.1.0", lifespan=lifespan)
app.state.limiter = limiter

app.add_middleware(SessionMiddleware, secret_key=settings.SESSION_SECRET)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")


@app.exception_handler(LoginRequired)
async def login_required_handler(request: Request, exc: LoginRequired):
    return RedirectResponse(url="/login", status_code=303)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)


@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Not found"}, status_code=404)
    return templates_response(request, "error.html", {"code": 404, "message": "Page not found"}, 404)


@app.exception_handler(500)
async def server_error_handler(request: Request, exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Internal server error"}, status_code=500)
    return templates_response(request, "error.html", {"code": 500, "message": "Something went wrong"}, 500)


def templates_response(request, template, context, status_code):
    from fastapi.templating import Jinja2Templates
    t = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
    return t.TemplateResponse(template, {"request": request, **context}, status_code=status_code)


app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(folders.router)
app.include_router(emails.router)
app.include_router(rules.router)
app.include_router(tasks.router)
app.include_router(sync.router)
app.include_router(calendar.router)
app.include_router(user_settings.router)
app.include_router(labels.router)
app.include_router(subtasks.router)
app.include_router(export.router)
app.include_router(ws.router)
app.include_router(pages.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
