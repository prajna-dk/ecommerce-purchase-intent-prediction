# Presentation Outline (10 slides)

1. **Title and objective:** E-Commerce Purchase Intent Prediction, end-to-end analytical workflow.
2. **Business context:** Low conversion rate, targeting trade-off, no measured causal uplift.
3. **Data:** 12,000 sessions; 1,886 buyers; 15.72% conversion; key behavioural fields.
4. **Exploration:** Use `reports/figures/01_outcome.png`, `03_month.png`, `04_visitor.png`; interpret patterns cautiously.
5. **Data preparation:** Data quality, engineered features, categorical encoding and leakage safeguards.
6. **Model comparison:** Six algorithms, A with PageValues vs B without; best A CatBoost PR-AUC 0.8462; best B Random Forest PR-AUC 0.5281.
7. **Final model:** Random Forest B, tuned CV PR-AUC 0.5286; held-out test PR-AUC 0.5447; precision 0.6311; recall 0.4085.
8. **Threshold economics:** 0.72; 806 flagged, 500 buyers caught, 970 illustrative value units on the exported training threshold table. Explain assumptions and that this is not test performance or realized lift.
9. **Dashboard walkthrough:** Five Power BI page screenshots under `bi/screenshots/`; mention that page 4 precision/recall are pooled (see `docs/07_dashboard_notes.md`). Optionally show the Streamlit live-scoring section.
10. **Serving, limitations and next steps:** FastAPI + Streamlit + MLflow built and tested; Docker, CI and AWS config written but not yet run. Next: calibration, randomised uplift experiment, monitoring and drift checks.

All numbers are grounded in the included project artifacts. This is an outline, **not** a completed slide deck.
