"""Periodic email sync scheduler."""

import logging
import threading

from app.config import settings
from app.database import SessionLocal
from app.models.account import Account
from app.services.sync_service import get_sync_status, sync_account_full

logger = logging.getLogger(__name__)

_timer: threading.Timer | None = None
_running = False


def _run_sync():
    global _running
    if _running:
        return
    _running = True
    try:
        db = SessionLocal()
        try:
            accounts = db.query(Account).all()
            for account in accounts:
                status = get_sync_status(account.id)
                if status.status == "running":
                    continue
                logger.info("Auto-sync starting for %s", account.email)
                sync_account_full(account.id)
        finally:
            db.close()
    except Exception as e:
        logger.error("Scheduler error: %s", e)
    finally:
        _running = False
        _schedule_next()


def _schedule_next():
    global _timer
    interval = settings.SYNC_INTERVAL_MINUTES * 60
    _timer = threading.Timer(interval, _run_sync)
    _timer.daemon = True
    _timer.start()


def start_scheduler():
    logger.info(
        "Starting auto-sync scheduler (every %d min)", settings.SYNC_INTERVAL_MINUTES
    )
    _schedule_next()


def stop_scheduler():
    global _timer
    if _timer:
        _timer.cancel()
        _timer = None
    logger.info("Scheduler stopped")
