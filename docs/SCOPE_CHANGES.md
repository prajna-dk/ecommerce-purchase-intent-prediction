# Scope changes against the PRD

The PRD asks for a change log (document control section). The PRD file itself is left untouched; changes are recorded here.

| Change | Reason |
|---|---|
| Power BI report (`bi/dashboard.pbix`, five pages) built **in addition to** the PRD's Streamlit dashboard | The project began on a CSV + Power BI route. The Streamlit app was added to meet the PRD; both are kept. |
| Data under `data/` (with `data/raw/`) instead of `dataset/` | Original layout; all paths come from `config/config.yaml`. |
| `helpers.py` stays at the repository root rather than under `src/` | The saved model pickle references `helpers.add_features`; moving it would break `joblib.load`. |
| Notebooks numbered `00`-`07` by stage instead of `01_eda ... 04_xai` | Original layout; mapping is in the README. |
| MySQL stage added (`sql/`) | Part of the original brief. Logic is regression-tested in SQLite (`tests/test_sql_logic.py`); a MySQL Workbench run is still left to the owner. |
| Final model uses scenario B (no `PageValues`) | Leakage control, documented in `docs/04_prep_decisions.md` and `docs/MODEL_CARD.md`. |
| Only the Stage-5 winner (Random Forest) was grid-tuned | Time-boxing; the other five use fixed, documented settings. |
| Added after review: `config/`, `src/`, API explanations, Streamlit app, tests, Docker, CI, MLflow script, AWS config, trainer class, imbalance benchmark, correlation/SpecialDay EDA | Closing gaps listed in `docs/PRD_COMPLIANCE_AUDIT.md`. |
