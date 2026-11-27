# 🛒 Purchase-Intent Prediction with Explainable AI

![Python](https://img.shields.io/badge/python-3.12-blue)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6.1-orange)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B)
![Tests](https://img.shields.io/badge/tests-43-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

Predict whether an online shopping session ends in a purchase, **explain every prediction** with SHAP and LIME,
and serve it through a **FastAPI** service, a **Streamlit** dashboard and a **Power BI** report.

## Highlights

| | |
|---|---|
| **Data** | 12,000 anonymised e-commerce sessions, 1,886 buyers (**15.72 %** conversion) |
| **Model** | Random Forest, trained **without `PageValues`** to avoid target leakage |
| **Held-out test** | PR-AUC **0.5447** · precision **0.6311** · recall **0.4085** at threshold **0.72** |
| **Confusion matrix** | `[[1933, 90], [223, 154]]` (2,400 test sessions) |
| **Top drivers (SHAP)** | `ProductRelated`, `ExitRates`, `total_pages`, `BounceRates`, `total_duration` |

Accuracy is deliberately not the headline: predicting "no purchase" for everyone is 84.28 % accurate and finds zero buyers.

> **Read this first.** Value figures (conversion value 50, nudge cost 5, 20 % nudge success) are illustrative assumptions,
> not measured uplift. Scores are uncalibrated rankings, and SHAP explains the model, not what causes purchases.
> See the [model card](docs/MODEL_CARD.md).

## Why `PageValues` is excluded

Sessions with `PageValues = 0` never purchased (0 of 6,612); those above 0 converted 35 % (1,886 of 5,388). The feature
mirrors the outcome and is probably only known near checkout. Including it lifts CV PR-AUC from 0.5281 to 0.8462, which
shows the leakage risk rather than a usable model. The final model therefore scores sessions without it.

## Screenshots

| Overview | Threshold and money |
|---|---|
| ![Overview](bi/screenshots/page1_overview.png) | ![Threshold](bi/screenshots/page4_threshold.png) |
| **Model comparison** | **Explainability** |
| ![Models](bi/screenshots/page3_models.png) | ![Explainability](bi/screenshots/page5_explainability.png) |

<p align="center"><img src="reports/figures/shap_importance.png" width="560" alt="Global SHAP importance"></p>

## Quick start

Tested on Python 3.12. The saved model requires **scikit-learn 1.6.1**, which `requirements.txt` pins.

```bash
git clone <your-repo-url> && cd purchase_intent_project
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q                                              # 43 tests (one needs requirements-notebooks.txt)
```

```bash
uvicorn app:app --reload                               # API       -> http://localhost:8000/docs
streamlit run dashboard/streamlit_app.py               # Dashboard -> http://localhost:8501
docker compose up --build                              # both in containers
python scripts/log_to_mlflow.py                        # log + register the model
mlflow ui --backend-store-uri sqlite:///mlflow.db      # browse runs
```

### Score a session

```bash
curl -s -X POST http://localhost:8000/predict -H 'content-type: application/json' -d '{
  "Month": "Nov", "OperatingSystems": 2, "Browser": 2, "Region": 3, "TrafficType": 2,
  "VisitorType": "Returning_Visitor", "ProductRelated": 80, "ProductRelated_Duration": 2500,
  "ExitRates": 0.01, "BounceRates": 0.0
}'
```

Returns `probability`, `will_convert`, `threshold`, `confidence`, `risk_band` and the top SHAP `top_contributors`.
Invalid input gives HTTP 422; unseen category IDs (for example a new `Region`) are accepted. Full reference: [docs/API.md](docs/API.md).

## How it works

```
CSV -> feature engineering + ColumnTransformer -> Random Forest -> threshold 0.72
                         \_______ one saved pipeline (models/final_model.joblib) _______/
                                         |                |               |
                                    FastAPI API     Streamlit app    Power BI CSVs
```

The API, dashboard, notebooks and MLflow all load the same fitted pipeline, so there is no train/serve skew.
Diagrams: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Repository layout

| Path | Contents |
|---|---|
| `config/config.yaml` | Paths, seed, schema, confidence and risk-band settings |
| `src/purchase_intent/` | Config, data validation, scoring with SHAP, API, trainer classes |
| `helpers.py` | Feature engineering and sklearn pipeline (kept at root: the model pickle references it) |
| `app.py`, `dashboard/` | API entry point and six-section Streamlit app |
| `notebooks/` | `00_setup` to `07_predict_demo`, runnable in Colab or locally |
| `sql/` | MySQL table, business questions, views, results tables |
| `data/`, `models/`, `reports/`, `bi/` | Datasets, saved model, results and figures, Power BI file and exports |
| `scripts/` | MLflow logging, imbalance benchmark, extra EDA, saved-score evaluation |
| `tests/` | pytest suite |
| `docker/`, `docker-compose.yml`, `.github/workflows/`, `deploy/aws/` | Containers, CI, AWS ECS/ECR |
| `docs/` | Model card, architecture, API, AWS guide, PRD audit, scope changes, stage notes |

## Verification status

| Area | Status |
|---|---|
| Tests, lint, format | Pass from a clean virtualenv |
| API (real `uvicorn` run), Streamlit (headless), MLflow (log, register, reload) | Run and verified |
| Notebooks 03, 05, 07 | Re-executed locally; outputs reproduced |
| Docker images, GitHub Actions, AWS deploy | **Written, not yet run** |
| Power BI `.pbix`, MySQL Workbench run | Supplied by the author; not re-opened or re-run |

Requirement-by-requirement detail: [docs/PRD_COMPLIANCE_AUDIT.md](docs/PRD_COMPLIANCE_AUDIT.md).

## Reproducing the analysis

Run notebooks `00` to `07` in order. In **Colab**, place the folder in `MyDrive/purchase_intent_project` and run the
first cell. **Locally**, `pip install -r requirements-notebooks.txt` and start Jupyter in the project root.
SQL steps: [docs/runbooks/stage2_mysql_workbench.md](docs/runbooks/stage2_mysql_workbench.md).

## Limitations

- Single offline dataset; no calibration, drift or out-of-time validation.
- Real uplift needs a randomised experiment; net values here are scenarios.
- Behavioural data is sensitive. Never tie scores to personal identifiers.

## Licence

MIT, see [LICENSE](LICENSE). The data is synthetic/anonymised and came with a course brief (`docs/PRD.docx`);
confirm you may redistribute both before making the repository public.
