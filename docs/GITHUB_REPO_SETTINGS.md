# GitHub repository settings

**Repository name:** `purchase-intent-xai`

**Description (About box, 230 characters):**
End-to-end e-commerce purchase-intent prediction: leakage-aware Random Forest with SHAP/LIME explanations, FastAPI scoring API, Streamlit and Power BI dashboards, MLflow tracking, Docker and CI. Imbalance-aware, honest evaluation.

**Shorter alternative (under 120 characters):**
Explainable purchase-intent prediction: Random Forest + SHAP/LIME, FastAPI, Streamlit, Power BI, MLflow, Docker.

**Topics:** `machine-learning` `explainable-ai` `shap` `lime` `scikit-learn` `random-forest` `fastapi` `streamlit` `power-bi` `mlflow` `docker` `imbalanced-data` `e-commerce` `purchase-intent` `data-science`

**Website:** leave blank (or your deployed dashboard URL).

## First push
```bash
git init -b main
git add .
git commit -m "Initial commit: purchase-intent prediction with explainable AI"
git remote add origin https://github.com/<your-username>/purchase-intent-xai.git
git push -u origin main
```
`models/final_model.joblib` is 11 MB (zlib-compressed; predictions are bit-identical to the original 32.9 MB file), under GitHub's 25 MB web-upload limit and 100 MB push limit. After pushing, check the **Actions** tab: the
CI and Docker jobs have not run before.
