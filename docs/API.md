# API reference

Start: `uvicorn app:app --reload` (from the project root). Interactive docs: `http://localhost:8000/docs`.

## `GET /health`
Readiness probe. `{"status": "ok", "model": "Random Forest", "threshold": 0.72, "version": "1.0.0"}`.
`status` is `unavailable` until the model has loaded.

## `POST /predict`
Body: one session. Required: `Month`, `OperatingSystems`, `Browser`, `Region`, `TrafficType`, `VisitorType`.
All other fields default to 0 / false.

| Field | Rule |
|---|---|
| `Month` | One of Jan, Feb, Mar, Apr, May, June, Jul, Aug, Sep, Oct, Nov, Dec |
| `VisitorType` | `New_Visitor`, `Returning_Visitor` or `Other` |
| `Administrative`, `Informational`, `ProductRelated` | integer >= 0 |
| `*_Duration`, `PageValues` | number >= 0 (`PageValues` is accepted but ignored by the final model) |
| `BounceRates`, `ExitRates`, `SpecialDay` | number in [0, 1] |
| `OperatingSystems`, `Browser`, `Region`, `TrafficType` | integer >= 0; unseen IDs are accepted |
| `Weekend` | boolean |
| any other field | rejected (HTTP 422) |

Response:

| Field | Meaning |
|---|---|
| `probability` | Uncalibrated purchase score in [0, 1] |
| `will_convert` | `probability >= threshold` |
| `threshold` | 0.72 |
| `confidence` | `high` / `medium` / `low`: distance from the threshold |
| `risk_band` | `High` / `Medium` / `Low` |
| `top_contributors` | Up to 5 items: `feature`, `value`, `shap_value`, `effect` (positive SHAP raises the score) |

Errors: HTTP 422 with Pydantic details for invalid or missing input.

## Operational notes
- The model and SHAP explainer load once at startup (FastAPI lifespan); a request before startup loads them lazily.
- Each request logs `method`, `path`, `status` and `duration_ms`. Set `LOG_LEVEL` to change verbosity.
- Override the model file with `PI_MODEL_PATH` and the config with `PI_CONFIG`.
