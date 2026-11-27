# PRD Compliance Audit

Source of truth: `docs/PRD.docx`. First audit: 28 October 2026 (supplied archive). **This update: 27 November 2026**, after the
gaps were filled. "Verified" states how each item was checked in the review environment (Python 3.12, scikit-learn 1.6.1).

| PRD area | Status | Evidence | Verified how |
|---|---|---|---|
| Data + dictionary | Done | `data/raw/` | Row, column and conversion counts asserted in `tests/test_config_and_data.py` |
| 4.1 Ingestion and config | Done | `config/config.yaml`, `src/purchase_intent/{config,data}.py` | Unit tests: missing file, missing column, bad target, unknown month |
| 4.2 Preprocessing | Done | `helpers.build_pipeline`; imbalance benchmark `reports/imbalance_strategy_benchmark.csv` | Notebook 03 regenerates the split byte-for-byte; benchmark script executed |
| 4.3 EDA | Done | `notebooks/02_eda.ipynb`, `scripts/extra_eda.py`, `docs/03_eda_insights.md` | Notebook and script executed |
| 4.4 Features and selection | **Partial** | Six derived features; SHAP + permutation importance | All features were kept; no removal test was run |
| 4.5 Six models, metrics, threshold, artifact | Done (one note) | Notebooks 04/04b, `src/purchase_intent/training.py`, `models/` | Trainer refit reproduces saved test PR-AUC 0.5447. Only the winner (Random Forest) was grid-tuned |
| 4.6 SHAP, LIME, model card | Done | Notebook 05, `docs/MODEL_CARD.md`, API `top_contributors`, dashboard | Notebook 05 reproduces notes and importance table identically |
| 4.7 FastAPI | Done | `src/purchase_intent/api.py`, `app.py`, `docs/API.md` | API tests and a real `uvicorn` run with only `requirements-api.txt` installed |
| 4.8 Streamlit (six sections, live scoring) | Done | `dashboard/streamlit_app.py` | All six sections and a live-scoring submit run headless (`AppTest`, `tests/test_dashboard.py`). Not viewed in a browser |
| 4.9 MLflow | Done | `scripts/log_to_mlflow.py` | Run logged, model registered with signature, reloaded and re-scored (PR-AUC 0.5447) |
| 4.9 Dockerfiles + compose | **Written, not run** | `docker/`, `docker-compose.yml` | YAML syntax only. No Docker in the review environment |
| 4.9 GitHub Actions CI | **Written, not run** | `.github/workflows/ci.yml` | YAML syntax only; the same ruff, black and pytest steps pass locally from a clean venv |
| 4.9 AWS-ready config | **Written, not run** | `deploy/aws/`, `docs/AWS_DEPLOYMENT.md` | `bash -n` and JSON validity only |
| 5 Code quality | Done for `src/`, `tests/`, `scripts/`, `dashboard/` | ruff + black clean; type hints and docstrings; logging; no bare `except`; pinned deps | CI commands run locally. `helpers.py` is formatted but has no type hints |
| Tests | Done | 43 pytest tests | Pass in a clean venv built from `requirements-dev.txt` |
| 6-7 Architecture and structure | Done with deviations | `docs/ARCHITECTURE.md`, `docs/SCOPE_CHANGES.md` | Mermaid diagrams are not rendered here |
| Clean-checkout README, pinned deps | Done | `README.md`, `requirements*.txt` | `pip install -r requirements-dev.txt` plus `pytest` in a fresh venv |
| Final report | Done | `reports/final_project_report.md` | Numbers cross-checked against artifacts |
| Presentation | **Outline only** | `presentation/PRESENTATION_OUTLINE.md` | No slide deck exists |
| Demo recording | **Not done** | n/a | Needs a screen recording by the owner |

## Still open (needs you, not code)
1. Run `docker compose up --build` and push to GitHub so the CI and Docker jobs run for the first time.
2. Run the SQL in MySQL Workbench (`docs/runbooks/stage2_mysql_workbench.md`). The query logic is tested in SQLite, not MySQL.
3. Open `bi/dashboard.pbix` in Power BI Desktop; it was not opened here. See `docs/07_dashboard_notes.md` for three things to fix.
4. Build the slide deck from the outline and record the demo.
5. Confirm you may publish the PRD and dataset (see the README licence note).
