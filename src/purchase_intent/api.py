"""FastAPI service: /predict, /health and auto-generated docs at /docs."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import __version__
from .config import load_settings
from .logging_utils import configure_logging
from .scoring import Scorer

logger = logging.getLogger("purchase_intent.api")
SETTINGS = load_settings()


class SessionIn(BaseModel):
    """One shopping session. Category IDs may be unseen values; they are handled."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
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
        },
    )

    Administrative: int = Field(0, ge=0)
    Administrative_Duration: float = Field(0.0, ge=0)
    Informational: int = Field(0, ge=0)
    Informational_Duration: float = Field(0.0, ge=0)
    ProductRelated: int = Field(0, ge=0)
    ProductRelated_Duration: float = Field(0.0, ge=0)
    BounceRates: float = Field(0.0, ge=0, le=1)
    ExitRates: float = Field(0.0, ge=0, le=1)
    PageValues: float = Field(0.0, ge=0)
    SpecialDay: float = Field(0.0, ge=0, le=1)
    Month: str
    OperatingSystems: int = Field(..., ge=0)
    Browser: int = Field(..., ge=0)
    Region: int = Field(..., ge=0)
    TrafficType: int = Field(..., ge=0)
    VisitorType: str
    Weekend: bool = False

    @field_validator("Month")
    @classmethod
    def _month(cls, value: str) -> str:
        if value not in SETTINGS.months:
            raise ValueError(f"Month must be one of {list(SETTINGS.months)}")
        return value

    @field_validator("VisitorType")
    @classmethod
    def _visitor(cls, value: str) -> str:
        if value not in SETTINGS.visitor_types:
            raise ValueError(f"VisitorType must be one of {list(SETTINGS.visitor_types)}")
        return value


class Contributor(BaseModel):
    feature: str
    value: Any = None
    shap_value: float
    effect: str


class PredictionOut(BaseModel):
    probability: float = Field(..., description="Uncalibrated purchase score in [0, 1]")
    will_convert: bool
    threshold: float
    confidence: str = Field(..., description="high / medium / low margin from threshold")
    risk_band: str
    top_contributors: list[Contributor]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the model and SHAP explainer once at startup."""
    configure_logging()
    app.state.scorer = Scorer.load(SETTINGS)
    yield


app = FastAPI(
    title="Purchase Intent API",
    version=__version__,
    description="Scores a shopping session and explains the top behavioural drivers.",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Structured one-line request log."""
    start = time.perf_counter()
    response = await call_next(request)
    logger.info(
        "method=%s path=%s status=%s duration_ms=%.1f",
        request.method,
        request.url.path,
        response.status_code,
        (time.perf_counter() - start) * 1000,
    )
    return response


def get_scorer(request: Request) -> Scorer:
    """Return the startup-loaded scorer, loading it lazily if startup did not run.

    Startup normally loads the model once. The lazy path covers clients such as
    ``TestClient(app)`` used without a ``with`` block, which skip lifespan events.
    """
    scorer = getattr(request.app.state, "scorer", None)
    if scorer is None:
        logger.warning("Model not loaded at startup; loading on first request")
        scorer = request.app.state.scorer = Scorer.load(SETTINGS)
    return scorer


@app.get("/health", tags=["ops"])
def health(request: Request) -> dict[str, Any]:
    """Readiness probe: reports whether the model is loaded."""
    scorer: Scorer | None = getattr(request.app.state, "scorer", None)
    return {
        "status": "ok" if scorer else "unavailable",
        "model": scorer.info.get("model") if scorer else None,
        "threshold": scorer.threshold if scorer else None,
        "version": __version__,
    }


@app.post("/predict", response_model=PredictionOut, tags=["scoring"])
def predict(session: SessionIn, scorer: Scorer = Depends(get_scorer)) -> dict[str, Any]:
    """Return decision, score, confidence and top SHAP contributors for one session."""
    return scorer.score(session.model_dump())
