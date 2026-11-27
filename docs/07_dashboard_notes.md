# Dashboard notes (Power BI)

| Page | Main message | Screenshot |
|---|---|---|
| 1 Overview | Conversion rate, monthly pattern, visitor-type differences | `bi/screenshots/page1_overview.png` |
| 2 Funnel and segments | Engagement funnel, traffic-source and month x visitor-type conversion | `page2_funnel_segments.png` |
| 3 Models | Cross-validated PR-AUC with vs without PageValues | `page3_models.png` |
| 4 Threshold and money | Precision, recall and illustrative net value across thresholds | `page4_threshold.png` |
| 5 Explainability | Global SHAP drivers, per-session drivers, conversion by risk band | `page5_explainability.png` |

## Data source
CSV imports (not a live MySQL connection): `data/clean_sessions.csv` and `bi/sessions_scored.csv` (merged on `session_id`
into `v_sessions_enriched`), `bi/model_results.csv`, `bi/threshold_table.csv`, `bi/feature_importance.csv`.
Measures: `bi/POWER_BI_MEASURES.dax.txt`. The SQL views in `sql/` are an equivalent MySQL route.

## Read these figures correctly (checked against the exported data)
- **Page 4 Precision 62.29 % / Recall 34.68 % / Flagged 1K are pooled** over all 12,000 sessions: 806 training out-of-fold
  flags + 244 held-out test flags = 1,050 flagged, 654 buyers caught. They are **not** the test metrics
  (precision 63.11 %, recall 40.85 %, 244 flagged, 154 caught). Quote test metrics from `models/model_info.json`.
- **Page 4 "Maximum estimated net value 970"** comes from the training out-of-fold threshold table only (806 flagged, 500 caught).
  The test set at 0.72 gives 320 illustrative units (154 x 50 x 0.2 - 244 x 5).
- **Page 5 risk bands (pooled):** High 1,050 sessions / 654 buyers (62.29 %); Medium 2,116 / 637 (30.10 %); Low 8,834 / 595 (6.74 %).
- **Page 2 funnel is nearly flat:** 11,997 of 12,000 sessions (99.98 %) viewed a product page, so "Product Engagement Rate" carries
  almost no information. It is a proxy, not cart or checkout tracking.
- Scores are uncalibrated and the 50 / 5 / 20 % economics are assumptions.

## Known issues to fix in Power BI Desktop (not editable from outside)
1. **Traffic-source chart (page 2):** the axis shows 0 to 20 as numbers. `TrafficType` is a category ID; set the axis type to
   *Categorical* (or convert the column to text) so bars are labelled by ID, not placed on a numeric scale.
2. **Page 4 cards:** add a slicer on `score_source` (`test_holdout` / `train_oof`) or relabel the cards "pooled train OOF + test".
3. **Page 1 `Buyers` card** displays "2K"; set the display unit to *None* to show 1,886.

## Refresh
Re-run notebook `06_export.ipynb`, replace the four CSVs in `bi/`, and choose Refresh in Power BI. Update file paths if prompted.

## Verification
- [x] Five pages present (five screenshots reviewed)
- [x] `bi/dashboard.pbix` and five screenshots are in the repository
- [x] Headline numbers on the screenshots reconcile with `bi/*.csv` (see the pooled-metrics note above)
- [ ] Slicers, month order and refresh tested by opening the `.pbix` (not possible outside Power BI Desktop)
- [ ] Three issues above fixed
