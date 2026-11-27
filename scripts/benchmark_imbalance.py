"""Benchmark three class-imbalance strategies (PRD section 4.2) without test-set leakage.

Strategies, all on the selected Random Forest in scenario B (no PageValues), using the same
stratified 5-fold CV on training data only:
  1. class_weight='balanced_subsample'   (what the project uses)
  2. SMOTE inside the CV pipeline        (oversampling fitted per fold)
  3. no weighting, threshold tuning only

Run from the project root: python scripts/benchmark_imbalance.py
Writes reports/imbalance_strategy_benchmark.csv
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pandas as pd  # noqa: E402
from imblearn.over_sampling import SMOTE  # noqa: E402
from imblearn.pipeline import Pipeline as ImbPipeline  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.metrics import average_precision_score, precision_score, recall_score  # noqa: E402
from sklearn.model_selection import StratifiedKFold, cross_val_predict  # noqa: E402

import helpers  # noqa: E402
from purchase_intent.config import load_settings  # noqa: E402
from purchase_intent.logging_utils import configure_logging  # noqa: E402

logger = logging.getLogger("benchmark_imbalance")


def rf(seed: int, weighted: bool) -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=300,
        min_samples_leaf=5,
        class_weight="balanced_subsample" if weighted else None,
        random_state=seed,
        n_jobs=1,
    )


def build(strategy: str, seed: int):
    base = helpers.build_pipeline(
        rf(seed, weighted=strategy == "class_weight"), use_pagevalues=False
    )
    if strategy != "smote":
        return base
    steps = [(n, clone(s)) for n, s in base.steps[:-1]]
    return ImbPipeline([*steps, ("smote", SMOTE(random_state=seed)), ("model", rf(seed, False))])


def main() -> None:
    configure_logging()
    cfg = load_settings()
    x_train, y_train, _, _ = helpers.load_train_test()  # test split is never touched
    cv = StratifiedKFold(5, shuffle=True, random_state=cfg.seed)
    rows = []
    for strategy in ("class_weight", "smote", "threshold_only"):
        logger.info("Strategy: %s", strategy)
        oof = cross_val_predict(
            build(strategy, cfg.seed), x_train, y_train, cv=cv, method="predict_proba", n_jobs=1
        )[:, 1]
        table = helpers.threshold_table(y_train, oof)
        best = table.sort_values(["net_value", "threshold"], ascending=[False, True]).iloc[0]
        at_half = (oof >= 0.5).astype(int)
        rows.append(
            {
                "strategy": strategy,
                "oof_pr_auc": round(float(average_precision_score(y_train, oof)), 4),
                "precision_at_0.5": round(
                    float(precision_score(y_train, at_half, zero_division=0)), 4
                ),
                "recall_at_0.5": round(float(recall_score(y_train, at_half)), 4),
                "best_threshold_by_net_value": float(best.threshold),
                "max_illustrative_net_value": float(best.net_value),
            }
        )
    out = pd.DataFrame(rows)
    path = cfg.root / "reports" / "imbalance_strategy_benchmark.csv"
    out.to_csv(path, index=False)
    print(out.to_string(index=False))
    logger.info("Wrote %s", path)


if __name__ == "__main__":
    main()
