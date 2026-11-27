"""OOP training interface shared by all six algorithms.

The estimator settings below are the ones used in ``notebooks/04_models.ipynb`` and
``notebooks/04b_final.ipynb``. Boosting libraries are imported lazily so the serving
code never needs them.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

import helpers

logger = logging.getLogger(__name__)

SCENARIOS = {"A_with_PageValues": True, "B_without_PageValues": False}
MODEL_NAMES = (
    "Logistic Regression",
    "Decision Tree",
    "Random Forest",
    "XGBoost",
    "LightGBM",
    "CatBoost",
)


def model_factories(y_train: pd.Series, seed: int = 42) -> dict[str, BaseEstimator]:
    """Return the six candidate estimators with imbalance handling built in."""
    from catboost import CatBoostClassifier
    from lightgbm import LGBMClassifier
    from xgboost import XGBClassifier

    ratio = float((y_train == 0).sum() / (y_train == 1).sum())
    return {
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=6, min_samples_leaf=20, class_weight="balanced", random_state=seed
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=seed,
            n_jobs=1,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=4,
            scale_pos_weight=ratio,
            random_state=seed,
            n_jobs=1,
            eval_metric="logloss",
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=300,
            learning_rate=0.05,
            class_weight="balanced",
            random_state=seed,
            verbose=-1,
            n_jobs=1,
        ),
        "CatBoost": CatBoostClassifier(
            iterations=300,
            learning_rate=0.05,
            depth=6,
            auto_class_weights="Balanced",
            random_seed=seed,
            verbose=False,
            thread_count=1,
        ),
    }


def _scorers() -> dict[str, Any]:
    return {
        "cv_pr_auc": lambda e, X, y: average_precision_score(y, e.predict_proba(X)[:, 1]),
        "cv_roc_auc": lambda e, X, y: roc_auc_score(y, e.predict_proba(X)[:, 1]),
        "cv_recall": lambda e, X, y: recall_score(y, e.predict(X)),
        "cv_precision": lambda e, X, y: precision_score(y, e.predict(X), zero_division=0),
        "cv_f1": lambda e, X, y: f1_score(y, e.predict(X)),
        "cv_accuracy": lambda e, X, y: accuracy_score(y, e.predict(X)),
    }


@dataclass
class ModelTrainer:
    """Common interface: build pipeline, cross-validate, fit."""

    name: str
    estimator: BaseEstimator
    use_pagevalues: bool = False
    seed: int = 42

    def pipeline(self) -> Pipeline:
        """Feature engineering + preprocessing + estimator (fitted per fold, no leakage)."""
        return helpers.build_pipeline(clone(self.estimator), use_pagevalues=self.use_pagevalues)

    def cross_validate(self, X: pd.DataFrame, y: pd.Series, n_splits: int = 5) -> dict[str, float]:
        """Stratified CV with the full metric suite; PR-AUC and recall lead."""
        cv = StratifiedKFold(n_splits, shuffle=True, random_state=self.seed)
        scores = cross_validate(
            self.pipeline(), X, y, cv=cv, scoring=_scorers(), n_jobs=1, error_score="raise"
        )
        return {k: round(float(np.mean(scores[f"test_{k}"])), 4) for k in _scorers()}

    def fit(self, X: pd.DataFrame, y: pd.Series, **params: Any) -> Pipeline:
        """Fit on the full training set. ``params`` use sklearn ``model__`` names."""
        pipe = self.pipeline()
        if params:
            pipe.set_params(**params)
        return pipe.fit(X, y)


def compare_models(
    X: pd.DataFrame,
    y: pd.Series,
    names: tuple[str, ...] = MODEL_NAMES,
    scenarios: dict[str, bool] | None = None,
    seed: int = 42,
) -> pd.DataFrame:
    """Cross-validate the chosen models in each PageValues scenario."""
    factories = model_factories(y, seed)
    rows = []
    for scenario, use_pv in (scenarios or SCENARIOS).items():
        for name in names:
            logger.info("CV %s / %s", scenario, name)
            metrics = ModelTrainer(name, factories[name], use_pv, seed).cross_validate(X, y)
            rows.append({"scenario": scenario, "model": name, **metrics})
    return pd.DataFrame(rows).sort_values(["scenario", "cv_pr_auc"], ascending=[True, False])
