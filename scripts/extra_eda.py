"""EDA items required by the PRD that the notebook did not cover: correlations and SpecialDay.

Run from the project root: python scripts/extra_eda.py
Writes reports/figures/06_correlations.png, reports/correlations_with_target.csv and
reports/special_day_conversion.csv. Rates are descriptive associations, not causal effects.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from purchase_intent.config import load_settings  # noqa: E402
from purchase_intent.data import load_sessions  # noqa: E402
from purchase_intent.logging_utils import configure_logging  # noqa: E402

logger = logging.getLogger("extra_eda")
NUMERIC = [
    "Administrative",
    "Administrative_Duration",
    "Informational",
    "Informational_Duration",
    "ProductRelated",
    "ProductRelated_Duration",
    "BounceRates",
    "ExitRates",
    "PageValues",
    "SpecialDay",
    "Converted",
]


def main() -> None:
    configure_logging()
    cfg = load_settings()
    df = load_sessions(settings=cfg)
    corr = df[NUMERIC].corr(method="spearman")  # rank-based: durations are heavily skewed
    target = corr["Converted"].drop("Converted").sort_values(key=abs, ascending=False)
    target.rename("spearman_with_Converted").round(4).to_csv(
        cfg.root / "reports" / "correlations_with_target.csv", index_label="feature"
    )

    fig, ax = plt.subplots(figsize=(9, 7.5))
    image = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(NUMERIC)), NUMERIC, rotation=60, ha="right")
    ax.set_yticks(range(len(NUMERIC)), NUMERIC)
    for i in range(len(NUMERIC)):
        for j in range(len(NUMERIC)):
            ax.text(j, i, f"{corr.iat[i, j]:.2f}", ha="center", va="center", fontsize=7)
    fig.colorbar(image, ax=ax, label="Spearman correlation")
    ax.set_title("Spearman rank correlations between session metrics and purchase")
    fig.tight_layout()
    fig.savefig(cfg.root / "reports" / "figures" / "06_correlations.png", dpi=150)

    special = (
        df.groupby("SpecialDay")["Converted"]
        .agg(sessions="size", buyers="sum", conversion_rate="mean")
        .round(4)
        .reset_index()
    )
    special.to_csv(cfg.root / "reports" / "special_day_conversion.csv", index=False)
    print(target.round(3).to_string())
    print(special.to_string(index=False))
    logger.info("Wrote correlation figure and tables to reports/")


if __name__ == "__main__":
    main()
