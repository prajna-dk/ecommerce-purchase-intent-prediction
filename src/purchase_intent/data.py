"""Data access layer: load session CSVs and validate their schema."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype

from .config import Settings, load_settings

logger = logging.getLogger(__name__)


class DataValidationError(ValueError):
    """Raised when a dataset does not match the expected schema."""


def validate_sessions(df: pd.DataFrame, settings: Settings, require_target: bool = True) -> None:
    """Check columns, dtypes, missing values and target values. Raises on failure."""
    expected = list(settings.raw_columns if require_target else settings.feature_columns)
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise DataValidationError(f"Missing expected columns: {missing}")
    if df[expected].isna().any().any():
        bad = df[expected].columns[df[expected].isna().any()].tolist()
        raise DataValidationError(f"Missing values found in columns: {bad}")
    text_cols = {"Month", "VisitorType"}
    for col in expected:
        if col in text_cols:
            continue
        series = df[col]
        if not (is_numeric_dtype(series) or is_bool_dtype(series)):
            raise DataValidationError(f"Column '{col}' must be numeric, found {series.dtype}")
    if require_target and not set(df[settings.target].unique()) <= {0, 1}:
        raise DataValidationError(f"Target '{settings.target}' must contain only 0/1")
    unknown_months = set(df["Month"].unique()) - set(settings.months)
    if unknown_months:
        raise DataValidationError(f"Unknown Month values: {sorted(unknown_months)}")


def load_sessions(path: str | Path | None = None, settings: Settings | None = None) -> pd.DataFrame:
    """Load a sessions CSV (default: the cleaned sessions file) and validate it.

    Raises:
        FileNotFoundError: if the file does not exist.
        DataValidationError: if the schema is wrong.
    """
    cfg = settings or load_settings()
    target = Path(path) if path else cfg.paths["clean_sessions"]
    if not target.is_file():
        logger.error("Sessions file not found: %s", target)
        raise FileNotFoundError(f"Sessions file not found: {target}")
    df = pd.read_csv(target)
    try:
        validate_sessions(df, cfg)
    except DataValidationError:
        logger.exception("Schema validation failed for %s", target)
        raise
    logger.info("Loaded %d sessions from %s", len(df), target)
    return df
