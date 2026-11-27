"""Logging setup shared by the API, dashboard and scripts."""

from __future__ import annotations

import logging
import os

_FORMAT = "%(asctime)s %(levelname)s %(name)s - %(message)s"


def configure_logging(level: str | None = None) -> None:
    """Configure root logging once. Level comes from the argument or LOG_LEVEL."""
    chosen = (level or os.environ.get("LOG_LEVEL", "INFO")).upper()
    logging.basicConfig(level=getattr(logging, chosen, logging.INFO), format=_FORMAT)
