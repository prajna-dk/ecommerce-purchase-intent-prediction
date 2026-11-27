# Model Card: Purchase-Intent Random Forest

| | |
|---|---|
| **Model** | `RandomForestClassifier` (400 trees, `min_samples_leaf=5`, `class_weight='balanced_subsample'`, seed 42) inside a scikit-learn `Pipeline` |
| **Scenario** | `B_without_PageValues` |
| **Decision threshold** | 0.72 (maximises illustrative net value on training out-of-fold predictions) |
| **Artifact** | `models/final_model.joblib` (feature engineering + preprocessing + model; zlib-compressed, 11 MB); metadata `models/model_info.json` |
| **Trained with** | scikit-learn 1.6.1. Other versions may fail to load or change predictions. |

## Intended use
Offline ranking of shopping sessions for analyst review and for planning hypothetical targeting (for example which
sessions a growth team might test a nudge on). It supports threshold and budget discussions.

## Not intended for
- Acting on individuals automatically, or any decision with legal or significant personal effect.
- Linking scores to personally identifying data. The model has no identifiers and none should be added.
- Claiming that an intervention causes extra purchases. This is a prediction model, not an uplift model.
- Use outside the data's distribution (other shops, other markets, other seasons) without re-validation.

## Data
12,000 anonymised/synthetic sessions; 1,886 buyers (15.72 %). Stratified 80/20 split, seed 42:
9,600 train (1,509 buyers) and 2,400 test (377 buyers). The test set was evaluated once and not used for tuning.
Months January and April are absent from the data.

## Features (final set, 17 raw inputs + derived)
- Raw counts and durations: `Administrative`, `Informational`, `ProductRelated` and their `_Duration` columns.
- Rates and context: `BounceRates`, `ExitRates`, `SpecialDay`, `Month`, `Weekend`, `VisitorType`.
- Category IDs (encoded as categories, not numbers): `OperatingSystems`, `Browser`, `Region`, `TrafficType`.
- Derived in `helpers.add_features`: `total_pages`, `total_duration`, `avg_time_per_page`, `product_page_share`,
  `product_time_share`, `is_returning`.
- **Excluded: `PageValues`.** In this data, sessions with `PageValues = 0` never purchased (0 of 6,612) and those with
  `PageValues > 0` converted 35.00 % (1,886 of 5,388), so the feature closely mirrors the outcome and is probably only
  known late in a visit. Including it lifts cross-validated PR-AUC from 0.5281 to 0.8462 (CatBoost), which is
  the size of the leakage risk, not a usable result.
- All derived features were kept; none were removed by a selection test.

## Performance
| Measure | Value |
|---|---|
| Cross-validated PR-AUC (train, tuned) | 0.5286 |
| **Held-out test PR-AUC** | **0.5447** (random-ranking baseline 0.1571) |
| Held-out test ROC-AUC | 0.8430 |
| Held-out precision / recall at 0.72 | 0.6311 / 0.4085 |
| Confusion matrix `[[TN, FP], [FN, TP]]` | `[[1933, 90], [223, 154]]` |
| Brier score, test (constant-prevalence baseline) | 0.1163 (0.1324) |
| Log loss, test (constant-prevalence baseline) | 0.3795 (0.4348) |

Algorithm comparison and both scenarios: `reports/model_results.csv`. Class-imbalance strategies (class weights vs SMOTE vs
threshold-only): `reports/imbalance_strategy_benchmark.csv`; class weights scored best (OOF PR-AUC 0.5242 vs 0.5211 and 0.4928).

## Explainability
Global SHAP ranking (500 held-out sessions): `ProductRelated`, `ExitRates`, `total_pages`, `BounceRates`, `total_duration`.
Local SHAP and LIME examples are in `reports/figures/`. The API returns per-session SHAP contributors. SHAP shows what the
model relies on, not what causes purchases.

## Limitations and risks
- **Calibration:** scores are rankings. In the reliability diagnostics the model beats a constant baseline, but no calibrator
  was fitted; do not read 0.72 as "72 % chance".
- **Economics:** the 50 / 5 / 20 % assumptions drive the threshold. Changing them moves the optimum
  (`reports/business_impact_sensitivity.csv`). Net value counts existing buyers that were flagged, not incremental purchases.
- **Recall:** at 0.72 the model finds about 41 % of buyers on the test set; it trades recall for precision by design.
- **Drift and scope:** single offline dataset, no out-of-time validation, no monitoring. Retrain and re-validate before reuse.
- **Fairness and privacy:** no personal attributes are present, but behavioural data can proxy for them. Review before any live use.

Additional diagnostics: `reports/evaluation_addendum.md`.
