"""ASGI entry point: ``uvicorn app:app --reload`` (run from the project root)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from purchase_intent.api import app  # noqa: E402,F401
