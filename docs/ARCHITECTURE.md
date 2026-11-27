# Architecture

Four layers: **data**, **ML**, **serving**, **MLOps**. Configuration (`config/config.yaml`) and logging cut across all four.

```mermaid
flowchart LR
    subgraph Data
        RAW[data/raw/ecommerce_sessions.csv] --> CLEAN[data/clean_sessions.csv]
        CLEAN --> SPLIT[train.csv / test.csv<br/>stratified 80/20, seed 42]
    end
    subgraph ML
        SPLIT --> PIPE[helpers.build_pipeline<br/>features + ColumnTransformer]
        PIPE --> CV[5-fold CV, 6 models x 2 scenarios]
        CV --> FINAL[Random Forest B + threshold 0.72]
        FINAL --> ART[models/final_model.joblib<br/>models/model_info.json]
        ART --> SHAP[SHAP + LIME + permutation]
        ART --> MLF[MLflow run + registered model]
    end
    subgraph Serving
        ART --> SCORER[purchase_intent.scoring.Scorer<br/>loaded once, cached SHAP explainer]
        SCORER --> API[FastAPI: /predict /health /docs]
        SCORER --> ST[Streamlit dashboard]
        ART --> BI[bi/*.csv to Power BI]
    end
    subgraph MLOps
        API --> D1[docker/Dockerfile.api]
        ST --> D2[docker/Dockerfile.dashboard]
        D1 --> DC[docker-compose.yml]
        D2 --> DC
        CI[GitHub Actions: ruff, black, pytest, docker build] --> DC
        DC --> AWS[ECR + ECS Fargate]
    end
```

## One session, CSV row to explained response

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI /predict
    participant S as Scorer (loaded at startup)
    C->>A: JSON session
    A->>A: Pydantic validation (422 on bad input)
    A->>S: session dict
    S->>S: add_features, scale, one-hot (handle_unknown=ignore)
    S->>S: Random Forest probability, threshold 0.72
    S->>S: SHAP TreeExplainer, aggregate to source columns
    S-->>A: probability, decision, confidence, top contributors
    A-->>C: JSON response
```

## Avoiding train/serve skew
The saved artifact is the **entire** pipeline (feature engineering, scaling, encoding, model). The API, dashboard, notebooks
and MLflow all load that one object, so no preprocessing is re-implemented. Unseen category IDs are ignored by the
encoder. The pickle references `helpers.add_features`, so `helpers.py` stays importable at the project root
(`PYTHONPATH=/app:/app/src` in the images).

## Design choices
- **Scenario B (no PageValues):** the score must be available early in a visit.
- **Confidence** is the distance of the score from the threshold (`high` >= 0.20, `medium` >= 0.08); scores are uncalibrated.
- **Risk bands** match the BI export: High >= threshold, Medium >= threshold / 2, else Low.
- **SHAP** values are computed per request with a cached `TreeExplainer`; nothing is recomputed over the training set.
