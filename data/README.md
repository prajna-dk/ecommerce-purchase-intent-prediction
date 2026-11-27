# Data

| File | Description |
|---|---|
| `raw/ecommerce_sessions.csv` | 12,000 sessions x 18 columns, as supplied (anonymised/synthetic) |
| `raw/data_dictionary.csv` | Column definitions |
| `raw/Ecom_purchase.zip` | Original delivery archive (also contains the PRD); used by `notebooks/00_setup.ipynb` |
| `clean_sessions.csv` | Adds `session_id` (1 to 12,000), `Weekend` as 0/1; 12,000 x 19 |
| `train.csv`, `test.csv` | Stratified 80/20 split, seed 42: 9,600 and 2,400 rows. Regenerate with `notebooks/03_prepare.ipynb` (identical output) |

`OperatingSystems`, `Browser`, `Region` and `TrafficType` are category IDs, not quantities. The data contains no personal identifiers.
