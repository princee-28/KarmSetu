"""Shared operational utilities."""
from __future__ import annotations

import logging
import os
from pathlib import Path


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(getattr(logging, os.getenv("HCA_LOG_LEVEL", "INFO").upper(), logging.INFO))
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        stream = logging.StreamHandler()
        stream.setFormatter(formatter)
        logger.addHandler(stream)
    return logger


def mask_employee_identifier(identifier: object) -> str:
    """Return a display-safe employee identifier for executive interfaces."""
    value = str(identifier)
    return f"•••{value[-4:]}" if len(value) > 4 else "••••"


def ensure_parent(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
