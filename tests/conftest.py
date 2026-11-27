"""Shared fixtures. Puts the project root and src/ on the import path."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from purchase_intent.config import load_settings  # noqa: E402


@pytest.fixture(scope="session")
def settings():
    return load_settings()


@pytest.fixture(scope="session")
def sample_session():
    return {
        "Administrative": 1,
        "Administrative_Duration": 14.65,
        "Informational": 0,
        "Informational_Duration": 0.0,
        "ProductRelated": 19,
        "ProductRelated_Duration": 283.88,
        "BounceRates": 0.008,
        "ExitRates": 0.042,
        "PageValues": 0.0,
        "SpecialDay": 0.0,
        "Month": "June",
        "OperatingSystems": 1,
        "Browser": 2,
        "Region": 1,
        "TrafficType": 1,
        "VisitorType": "Returning_Visitor",
        "Weekend": False,
    }
