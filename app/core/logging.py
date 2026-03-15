"""Logging configuration."""

import logging
import os
from datetime import datetime

from app.config import settings


def setup_logging() -> None:
    log_dir = settings.LOG_DIR
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(
        log_dir, f"lifeos_{datetime.now().strftime('%Y%m%d')}.log"
    )

    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
