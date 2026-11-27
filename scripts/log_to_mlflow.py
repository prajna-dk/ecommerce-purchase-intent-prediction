"""Log the selected model to MLflow and register it. No retraining happens here.

Usage (from the project root):
    python scripts/log_to_mlflow.py
    mlflow ui --backend-store-uri sqlite:///mlflow.db     # browse runs

Logs parameters, held-out metrics recomputed from the saved artifact, the
cross-validation table, the model with an inferred signature, and registers it.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import joblib  # noqa: E402
import mlflow  # noqa: E402
import mlflow.sklearn  # noqa: E402
from mlflow.models import infer_signature  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    average_precision_score,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)

import helpers  # noqa: E402
from purchase_intent.config import load_settings  # noqa: E402
from purchase_intent.logging_utils import configure_logging  # noqa: E402

logger = logging.getLogger("log_to_mlflow")


def main() -> None:
    configure_logging()
    cfg = load_settings()
    info = json.loads(cfg.paths["model_info"].read_text(encoding="utf-8"))
    pipeline = joblib.load(cfg.paths["model"])
    _, _, x_test, y_test = helpers.load_train_test()
    proba = pipeline.predict_proba(x_test)[:, 1]
    pred = (proba >= info["threshold"]).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()

    mlflow.set_tracking_uri(cfg.mlflow["tracking_uri"])
    mlflow.set_experiment(cfg.mlflow["experiment"])
    with mlflow.start_run(run_name=f"{info['model']}-{info['scenario']}") as run:
        mlflow.log_params(
            {
                "model": info["model"],
                "scenario": info["scenario"],
                "uses_PageValues": info["uses_PageValues"],
                "threshold": info["threshold"],
                "seed": cfg.seed,
                **{k.replace("model__", ""): v for k, v in info["best_params"].items()},
            }
        )
        mlflow.log_metrics(
            {
                "cv_pr_auc_stage5": info["stage5_cv_pr_auc"],
                "cv_pr_auc_tuned": info["tuned_cv_pr_auc"],
                "test_pr_auc": float(average_precision_score(y_test, proba)),
                "test_roc_auc": float(roc_auc_score(y_test, proba)),
                "test_precision": float(precision_score(y_test, pred)),
                "test_recall": float(recall_score(y_test, pred)),
                "test_tn": int(tn),
                "test_fp": int(fp),
                "test_fn": int(fn),
                "test_tp": int(tp),
            }
        )
        for key in ("model_results", "threshold_table", "feature_importance"):
            mlflow.log_artifact(str(cfg.paths[key]), artifact_path="reports")
        mlflow.log_artifact(str(cfg.paths["model_info"]), artifact_path="model_metadata")
        signature = infer_signature(x_test.head(50), pipeline.predict_proba(x_test.head(50)))
        mlflow.sklearn.log_model(
            pipeline,
            name="model",
            signature=signature,
            input_example=x_test.head(3),
            registered_model_name=cfg.mlflow["registered_model"],
            # Our own trusted artifact with a custom step (helpers.add_features); skops
            # (the MLflow 3 default) refuses custom functions, so use cloudpickle.
            serialization_format="cloudpickle",
        )
        logger.info(
            "Logged run %s and registered '%s'", run.info.run_id, cfg.mlflow["registered_model"]
        )


if __name__ == "__main__":
    main()
