"""Trainer reproduces the saved model; every estimator is constructible."""

import json

import numpy as np
import pytest
from sklearn.metrics import average_precision_score

import helpers
from purchase_intent.training import MODEL_NAMES, ModelTrainer, model_factories


@pytest.fixture(scope="module")
def data():
    return helpers.load_train_test()


def test_six_models_available(data):
    pytest.importorskip("xgboost")
    pytest.importorskip("lightgbm")
    pytest.importorskip("catboost")
    assert set(model_factories(data[1])) == set(MODEL_NAMES) and len(MODEL_NAMES) == 6


def test_refit_reproduces_saved_random_forest(data, settings):
    """Re-training the selected config gives the saved model's scores (seed 42)."""
    from sklearn.ensemble import RandomForestClassifier

    x_train, y_train, x_test, y_test = data
    info = json.loads(settings.paths["model_info"].read_text())
    rf = RandomForestClassifier(
        n_estimators=300,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=1,
    )
    fitted = ModelTrainer("Random Forest", rf, use_pagevalues=False).fit(
        x_train, y_train, **info["best_params"]
    )
    proba = fitted.predict_proba(x_test)[:, 1]
    assert round(average_precision_score(y_test, proba), 4) == info["test_pr_auc"]


def test_cross_validate_returns_full_metric_suite(data):
    from sklearn.linear_model import LogisticRegression

    x_train, y_train, _, _ = data
    small = x_train.iloc[:1500], y_train.iloc[:1500]
    out = ModelTrainer(
        "Logistic Regression", LogisticRegression(max_iter=500, class_weight="balanced")
    ).cross_validate(*small, n_splits=3)
    assert set(out) == {
        "cv_pr_auc",
        "cv_roc_auc",
        "cv_recall",
        "cv_precision",
        "cv_f1",
        "cv_accuracy",
    }
    assert all(np.isfinite(v) for v in out.values())
