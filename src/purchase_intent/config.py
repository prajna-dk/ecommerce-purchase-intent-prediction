"""Typed settings loaded from ``config/config.yaml``.

All paths in the YAML file are relative to the project root. The file location
can be overridden with the ``PI_CONFIG`` environment variable and the model
artifact with ``PI_MODEL_PATH``.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "config.yaml"


class ConfigError(RuntimeError):
    """Raised when the configuration file is missing or malformed."""


@dataclass(frozen=True)
class Settings:
    """Immutable view over the YAML configuration."""

    root: Path
    seed: int
    test_size: float
    target: str
    id_column: str
    paths: dict[str, Path]
    raw_columns: tuple[str, ...]
    categorical_columns: tuple[str, ...]
    months: tuple[str, ...]
    visitor_types: tuple[str, ...]
    top_k: int
    confidence_high_margin: float
    confidence_medium_margin: float
    risk_medium_fraction: float
    mlflow: dict[str, str]

    @property
    def feature_columns(self) -> tuple[str, ...]:
        """Model input columns (raw columns without the target)."""
        return tuple(c for c in self.raw_columns if c != self.target)


def _require(mapping: dict[str, Any], key: str) -> Any:
    if key not in mapping:
        raise ConfigError(f"Missing required config key: '{key}'")
    return mapping[key]


@lru_cache(maxsize=4)
def load_settings(config_path: str | None = None) -> Settings:
    """Load and validate settings. Results are cached per path."""
    path = Path(config_path or os.environ.get("PI_CONFIG", DEFAULT_CONFIG))
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"Config file is not valid YAML: {path}: {exc}") from exc

    root = PROJECT_ROOT
    paths = {k: root / v for k, v in _require(raw, "paths").items()}
    if override := os.environ.get("PI_MODEL_PATH"):
        paths["model"] = Path(override)
    schema, serving = _require(raw, "schema"), _require(raw, "serving")
    logger.debug("Loaded config from %s", path)
    return Settings(
        root=root,
        seed=int(_require(raw, "seed")),
        test_size=float(_require(raw, "test_size")),
        target=str(_require(raw, "target")),
        id_column=str(_require(raw, "id_column")),
        paths=paths,
        raw_columns=tuple(_require(schema, "raw_columns")),
        categorical_columns=tuple(_require(schema, "categorical_columns")),
        months=tuple(_require(schema, "months")),
        visitor_types=tuple(_require(schema, "visitor_types")),
        top_k=int(_require(serving, "top_k_contributors")),
        confidence_high_margin=float(_require(serving, "confidence_high_margin")),
        confidence_medium_margin=float(_require(serving, "confidence_medium_margin")),
        risk_medium_fraction=float(_require(serving, "risk_medium_fraction")),
        mlflow=dict(_require(raw, "mlflow")),
    )
