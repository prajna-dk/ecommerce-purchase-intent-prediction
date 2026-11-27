"""Load the saved pipeline once and score sessions with SHAP explanations."""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import dataclass
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

from .config import Settings, load_settings

logger = logging.getLogger(__name__)

# The pickled pipeline references ``helpers.add_features`` / ``helpers.original_name``.
if str(load_settings().root) not in sys.path:
    sys.path.insert(0, str(load_settings().root))
import helpers  # noqa: E402


class ModelLoadError(RuntimeError):
    """Raised when the model artifact or its metadata cannot be loaded."""


@dataclass
class Scorer:
    """Holds the fitted pipeline, threshold and a cached SHAP TreeExplainer."""

    settings: Settings
    pipeline: Any
    info: dict[str, Any]
    explainer: shap.TreeExplainer
    feature_names: list[str]

    @classmethod
    def load(cls, settings: Settings | None = None) -> "Scorer":
        """Load model, metadata and build the explainer (do this once at startup)."""
        cfg = settings or load_settings()
        model_path, info_path = cfg.paths["model"], cfg.paths["model_info"]
        for p in (model_path, info_path):
            if not p.is_file():
                raise ModelLoadError(f"Required artifact missing: {p}")
        try:
            pipeline = joblib.load(model_path)
            info = json.loads(info_path.read_text(encoding="utf-8"))
            names = list(pipeline.named_steps["prep"].get_feature_names_out())
            explainer = shap.TreeExplainer(pipeline.named_steps["model"])
        except Exception as exc:  # noqa: BLE001 - re-raised with context
            raise ModelLoadError(
                f"Could not load model from {model_path}. The artifact was trained "
                f"with scikit-learn 1.6.1; install the pinned requirements. ({exc})"
            ) from exc
        logger.info("Loaded %s (threshold %.2f)", info.get("model"), info["threshold"])
        return cls(cfg, pipeline, info, explainer, names)

    @property
    def threshold(self) -> float:
        return float(self.info["threshold"])

    def _to_frame(self, sessions: list[dict[str, Any]]) -> pd.DataFrame:
        frame = pd.DataFrame(sessions)
        missing = [c for c in self.settings.feature_columns if c not in frame.columns]
        if missing:
            raise ValueError(f"Missing session fields: {missing}")
        frame = frame[list(self.settings.feature_columns)].copy()
        frame["Weekend"] = frame["Weekend"].astype(int)
        return frame

    def confidence(self, probability: float) -> str:
        """Margin-based confidence label (scores are uncalibrated)."""
        margin = abs(probability - self.threshold)
        if margin >= self.settings.confidence_high_margin:
            return "high"
        if margin >= self.settings.confidence_medium_margin:
            return "medium"
        return "low"

    def risk_band(self, probability: float) -> str:
        """Same banding rule used when the BI export was produced."""
        if probability >= self.threshold:
            return "High"
        if probability >= self.threshold * self.settings.risk_medium_fraction:
            return "Medium"
        return "Low"

    def contributions(self, frame: pd.DataFrame) -> list[pd.Series]:
        """Per-row SHAP values (purchase class) aggregated to source columns."""
        encoded = self.pipeline[:-1].transform(frame)
        values = self.explainer.shap_values(encoded)
        if isinstance(values, list):
            values = values[1]
        values = np.asarray(values)
        if values.ndim == 3:
            values = values[:, :, 1]
        table = pd.DataFrame(values, columns=[helpers.original_name(n) for n in self.feature_names])
        grouped = table.T.groupby(level=0).sum().T
        return [grouped.iloc[i] for i in range(len(grouped))]

    def score(self, session: dict[str, Any], explain: bool = True) -> dict[str, Any]:
        """Score one session and return probability, decision, confidence, contributors."""
        frame = self._to_frame([session])
        probability = float(self.pipeline.predict_proba(frame)[0, 1])
        result: dict[str, Any] = {
            "probability": round(probability, 4),
            "will_convert": bool(probability >= self.threshold),
            "threshold": self.threshold,
            "confidence": self.confidence(probability),
            "risk_band": self.risk_band(probability),
            "top_contributors": [],
        }
        if explain:
            shap_row = self.contributions(frame)[0]
            derived = helpers.add_features(frame).iloc[0]
            top = shap_row.reindex(shap_row.abs().sort_values(ascending=False).index)
            for name, value in top.head(self.settings.top_k).items():
                shown = derived.get(name)
                result["top_contributors"].append(
                    {
                        "feature": name,
                        "value": None if shown is None else _plain(shown),
                        "shap_value": round(float(value), 5),
                        "effect": "raises purchase score" if value > 0 else "lowers purchase score",
                    }
                )
        return result


def _plain(value: Any) -> Any:
    """Convert numpy scalars to JSON-friendly Python values."""
    return value.item() if hasattr(value, "item") else value
