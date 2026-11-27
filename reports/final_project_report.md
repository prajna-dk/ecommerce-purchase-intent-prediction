# Final Project Report — E-Commerce Purchase-Intent Prediction

## Executive summary
This project predicts conversion from e-commerce session behaviour and presents its results in a five-page Power BI report. The supplied dataset contains **12,000 sessions**, **1,886 buyers**, and a **15.72% conversion rate**. The selected early-session model is a **Random Forest**, trained without PageValues to reduce potential timing/leakage concerns. Its held-out test PR-AUC is **0.5447**.

## Business objective and limitations
Rank sessions for potential engagement interventions while accounting for class imbalance and targeting costs. The data do not establish that any intervention causes additional purchases; all business-value calculations are hypothetical.

## Dataset and preparation
Source: `data/raw/ecommerce_sessions.csv`; prepared dataset: `data/clean_sessions.csv`. Target: `Converted`. Session identifiers are retained for analytics and joins. The project contains notebooks for data inspection, EDA, preparation, model evaluation, final training, explanation and export.

## Modelling and evaluation
Six algorithms were compared in five-fold cross-validation under two feature scenarios: A with PageValues, B without PageValues. Class-imbalance handling (class weights, SMOTE, threshold-only) was benchmarked on the selected model: class weights scored best (`reports/imbalance_strategy_benchmark.csv`). The best PR-AUC in A was **CatBoost** at **0.8462**; the best in B was **Random Forest** at **0.5281**. Scenario B was selected for early-session usability despite lower offline performance. The tuned training CV PR-AUC was **0.5286**.

### Final selected model
- Model: **Random Forest**
- Scenario: **B_without_PageValues**
- Selected threshold: **0.72**
- Held-out test PR-AUC: **0.5447**
- Held-out test precision: **0.6311**
- Held-out test recall: **0.4085**
- Confusion matrix: **TN=1933, FP=90, FN=223, TP=154**

## Decision threshold and business economics
Training out-of-fold threshold table (`bi/threshold_table.csv`) reaches its maximum estimated net value at **0.72**, with **806 flagged sessions**, **500 buyers caught**, and **970 illustrative value units**. Formula: `buyers_caught × 50 × 0.2 − flagged_sessions × 5`. These counts are from the threshold evaluation table, **not** the held-out test confusion matrix or a live campaign.

## Explainability
The project includes global SHAP feature importance (`bi/feature_importance.csv`), SHAP and LIME figures, and session-level top-driver exports. Mean absolute SHAP indicates influence magnitude, not positive direction or causality. See `docs/06_explainability_notes.md`.

## Dashboard
`bi/dashboard.pbix` contains the user-completed Power BI report with five pages: Overview; Funnel and Segments; Model Comparison; Threshold and Money; Explainability. Five screenshots are in `bi/screenshots/`. This report uses CSV imports. The PRD's Streamlit application is provided separately (`dashboard/streamlit_app.py`). The engagement funnel is a product-page activity proxy, not cart/checkout event tracking, and 99.98% of sessions (11,997) viewed a product page, so it is nearly flat. The page 4 precision/recall cards are pooled over training out-of-fold and test scores (1,050 flagged, 654 caught); the held-out test figures are those listed above. See `docs/07_dashboard_notes.md`.

## Requirements status
The PRD's serving and MLOps scope was added after the first review: a FastAPI service with SHAP contributors, a six-section Streamlit dashboard, an MLflow logging and registry script, Dockerfiles with Docker Compose, a GitHub Actions workflow, AWS ECS/ECR configuration, a typed config, a data-validation layer, an OOP trainer, and 43 pytest tests. The API, dashboard, MLflow flow and tests were executed and pass. **The Docker images, the GitHub Actions run and the AWS deployment were written but not executed** in the review environment. A slide deck and demo recording do not exist yet. See `docs/PRD_COMPLIANCE_AUDIT.md`.

## Responsible use and future work
Validate timing and leakage, evaluate calibration and out-of-time performance, establish actual intervention lift via randomized experiments, implement production serving and monitoring, and document privacy controls for behavioural data.

## Reproduction
`pip install -r requirements-dev.txt` then `pytest -q` (Python 3.12, scikit-learn 1.6.1). Run the API with `uvicorn app:app`, the dashboard with `streamlit run dashboard/streamlit_app.py`, or both with `docker compose up --build`. Notebooks `00` to `07` run in Colab or locally; notebooks 03 and 05 were re-executed and reproduced `train.csv`, `test.csv`, `docs/06_explainability_notes.md` and `reports/feature_importance.csv` identically. The Power BI file may need its CSV source paths updated on refresh.

## Evaluation extension: calibration, baselines, and business impact

See `reports/evaluation_addendum.md` for the measured reliability diagnostics, random-ranking and constant-score baselines, and sensitivity of hypothetical net value to intervention assumptions. These diagnostics use saved training OOF and held-out scores without refitting the model or changing its selected threshold. The business calculation is **not measured incremental revenue**.
