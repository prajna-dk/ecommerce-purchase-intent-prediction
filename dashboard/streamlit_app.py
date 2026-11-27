"""Streamlit dashboard. Loads saved artifacts only; it never retrains.

Run from the project root:  streamlit run dashboard/streamlit_app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from purchase_intent.config import load_settings  # noqa: E402
from purchase_intent.scoring import Scorer  # noqa: E402

st.set_page_config(page_title="Purchase Intent", page_icon="🛒", layout="wide")
SETTINGS = load_settings()
SECTIONS = [
    "1. Overview",
    "2. Live session scoring",
    "3. Funnel & cohort analytics",
    "4. Model comparison",
    "5. Explainability",
    "6. System & metrics",
]


@st.cache_resource(show_spinner="Loading model and explainer...")
def get_scorer() -> Scorer:
    """Load the pipeline and SHAP explainer once per server process."""
    return Scorer.load(SETTINGS)


@st.cache_data
def read_csv(key: str) -> pd.DataFrame:
    """Read a CSV listed under ``paths`` in config.yaml."""
    return pd.read_csv(SETTINGS.paths[key])


@st.cache_data
def read_json(key: str) -> dict:
    return json.loads(SETTINGS.paths[key].read_text(encoding="utf-8"))


def month_order(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Month"] = pd.Categorical(df["Month"], categories=list(SETTINGS.months), ordered=True)
    return df


def rate_table(df: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    return (
        df.groupby(by, observed=True)
        .agg(sessions=("Converted", "size"), buyers=("Converted", "sum"))
        .assign(conversion_rate=lambda t: t.buyers / t.sessions)
        .reset_index()
    )


def page_overview(sessions: pd.DataFrame, info: dict) -> None:
    st.title("Purchase-Intent Prediction with Explainable AI")
    st.caption("Offline ranking model for shopping sessions. Not a causal uplift model.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sessions", f"{len(sessions):,}")
    c2.metric("Buyers", f"{int(sessions.Converted.sum()):,}")
    c3.metric("Conversion rate", f"{sessions.Converted.mean():.2%}")
    c4.metric("Selected threshold", f"{info['threshold']:.2f}")
    st.subheader("Selected model")
    st.write(
        f"**{info['model']}** ({info['scenario']}), PageValues excluded to avoid timing "
        f"leakage. Held-out test PR-AUC **{info['test_pr_auc']:.4f}**, precision "
        f"**{info['test_precision']:.4f}**, recall **{info['test_recall']:.4f}**."
    )
    st.info(
        "Accuracy is misleading here: predicting 'no purchase' for everyone is right "
        f"{1 - sessions.Converted.mean():.2%} of the time and finds zero buyers."
    )


def page_scoring(scorer: Scorer) -> None:
    st.header("Live session scoring")
    with st.form("session"):
        a, b, c = st.columns(3)
        admin = a.number_input("Administrative pages", 0, 100, 1)
        admin_d = a.number_input("Administrative seconds", 0.0, 10000.0, 15.0)
        info_p = b.number_input("Informational pages", 0, 100, 0)
        info_d = b.number_input("Informational seconds", 0.0, 10000.0, 0.0)
        prod = c.number_input("Product pages", 0, 1000, 19)
        prod_d = c.number_input("Product seconds", 0.0, 100000.0, 284.0)
        d, e, f = st.columns(3)
        bounce = d.number_input("Bounce rate", 0.0, 1.0, 0.008, format="%.4f")
        exit_r = d.number_input("Exit rate", 0.0, 1.0, 0.042, format="%.4f")
        special = d.number_input("Special day", 0.0, 1.0, 0.0, step=0.2)
        month = e.selectbox("Month", list(SETTINGS.months), index=SETTINGS.months.index("June"))
        visitor = e.selectbox("Visitor type", list(SETTINGS.visitor_types), index=1)
        weekend = e.checkbox("Weekend")
        os_id = f.number_input("Operating system ID", 0, 99, 1)
        browser = f.number_input("Browser ID", 0, 99, 2)
        region = f.number_input("Region ID", 0, 99, 1)
        traffic = f.number_input("Traffic type ID", 0, 99, 1)
        submitted = st.form_submit_button("Score session")
    if not submitted:
        return
    session = {
        "Administrative": admin,
        "Administrative_Duration": admin_d,
        "Informational": info_p,
        "Informational_Duration": info_d,
        "ProductRelated": prod,
        "ProductRelated_Duration": prod_d,
        "BounceRates": bounce,
        "ExitRates": exit_r,
        "PageValues": 0.0,
        "SpecialDay": special,
        "Month": month,
        "OperatingSystems": os_id,
        "Browser": browser,
        "Region": region,
        "TrafficType": traffic,
        "VisitorType": visitor,
        "Weekend": weekend,
    }
    result = scorer.score(session)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Purchase score", f"{result['probability']:.3f}")
    m2.metric("Decision", "Likely buyer" if result["will_convert"] else "Not flagged")
    m3.metric("Confidence", result["confidence"])
    m4.metric("Risk band", result["risk_band"])
    st.caption(f"Flag threshold {result['threshold']:.2f}. Scores are uncalibrated ranking scores.")
    contrib = pd.DataFrame(result["top_contributors"])
    fig = px.bar(
        contrib.iloc[::-1],
        x="shap_value",
        y="feature",
        orientation="h",
        color="effect",
        title="Top behaviours behind this score (SHAP)",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(contrib, hide_index=True)


def page_funnel(sessions: pd.DataFrame) -> None:
    st.header("Funnel & cohort analytics")
    funnel = pd.DataFrame(
        {
            "stage": [
                "All sessions",
                "Viewed a product page",
                "Reached a page with value",
                "Converted",
            ],
            "sessions": [
                len(sessions),
                int((sessions.ProductRelated > 0).sum()),
                int((sessions.PageValues > 0).sum()),
                int(sessions.Converted.sum()),
            ],
        }
    )
    st.plotly_chart(px.funnel(funnel, x="sessions", y="stage"), width="stretch")
    st.caption("Descriptive engagement counts, not a proven chronological funnel.")
    left, right = st.columns(2)
    by_month = rate_table(month_order(sessions), "Month")
    left.plotly_chart(
        px.bar(by_month, x="Month", y="conversion_rate", title="Conversion by month"),
        width="stretch",
    )
    by_visitor = rate_table(sessions, "VisitorType")
    right.plotly_chart(
        px.bar(
            by_visitor, x="VisitorType", y="conversion_rate", title="Conversion by visitor type"
        ),
        width="stretch",
    )
    cohort = rate_table(month_order(sessions), ["Month", "VisitorType"])
    heat = cohort.pivot(index="VisitorType", columns="Month", values="conversion_rate")
    st.plotly_chart(
        px.imshow(heat, text_auto=".0%", aspect="auto", title="Month x visitor-type conversion"),
        width="stretch",
    )
    st.caption("Small cells are noisy; check the sample size before drawing conclusions.")
    traffic = rate_table(sessions, "TrafficType").sort_values("buyers", ascending=False)
    st.subheader("Traffic sources (category IDs)")
    st.dataframe(traffic, hide_index=True)


def page_models(results: pd.DataFrame) -> None:
    st.header("Model comparison (5-fold CV on training data)")
    fig = px.bar(
        results,
        x="model",
        y="cv_pr_auc",
        color="scenario",
        barmode="group",
        title="Cross-validated PR-AUC",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(
        results.sort_values(["scenario", "cv_pr_auc"], ascending=[True, False]), hide_index=True
    )
    st.warning(
        "Scenario A uses PageValues, which may only be known near checkout. "
        "Scenario B (selected) excludes it for early-session scoring."
    )


def page_explain(importance: pd.DataFrame) -> None:
    st.header("Explainability")
    top = importance.sort_values("shap_mean_abs", ascending=False).head(12)
    st.plotly_chart(
        px.bar(
            top.iloc[::-1],
            x="shap_mean_abs",
            y="feature",
            orientation="h",
            title="Global SHAP importance",
        ),
        width="stretch",
    )
    st.caption("Mean |SHAP| shows influence size, not direction or causality.")
    perm = importance.sort_values("perm_importance", ascending=False).head(12)
    st.plotly_chart(
        px.bar(
            perm.iloc[::-1],
            x="perm_importance",
            y="feature",
            orientation="h",
            title="Permutation importance",
        ),
        width="stretch",
    )
    figures = SETTINGS.root / "reports" / "figures"
    for name, caption in [
        ("shap_example.png", "SHAP: one example session"),
        ("lime_example.png", "LIME: the same session, independent lens"),
    ]:
        if (figures / name).is_file():
            st.image(str(figures / name), caption=caption)


def page_system(info: dict, thresholds: pd.DataFrame) -> None:
    st.header("System & metrics")
    cm = info["confusion_matrix"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Test PR-AUC", f"{info['test_pr_auc']:.4f}")
    c2.metric("Test precision", f"{info['test_precision']:.4f}")
    c3.metric("Test recall", f"{info['test_recall']:.4f}")
    st.table(
        pd.DataFrame(
            cm, index=["Actual: no purchase", "Actual: purchase"], columns=["Pred: no", "Pred: yes"]
        )
    )
    fig = px.line(
        thresholds,
        x="threshold",
        y="net_value",
        title="Illustrative net value by threshold (training OOF)",
    )
    fig.add_vline(x=info["threshold"], line_dash="dash")
    st.plotly_chart(fig, width="stretch")
    st.caption(
        f"Assumptions: value {info['conversion_value']}, success {info['nudge_success']}, "
        f"cost {info['nudge_cost']} per flagged session. Illustrative, not measured uplift."
    )
    calibration = SETTINGS.root / "reports" / "calibration_reliability.png"
    if calibration.is_file():
        st.image(
            str(calibration), caption="Reliability diagram (diagnostic, not a fitted calibrator)"
        )
    st.json(info, expanded=False)


def main() -> None:
    section = st.sidebar.radio("Section", SECTIONS)
    info = read_json("model_info")
    if section == SECTIONS[0]:
        page_overview(read_csv("clean_sessions"), info)
    elif section == SECTIONS[1]:
        page_scoring(get_scorer())
    elif section == SECTIONS[2]:
        page_funnel(read_csv("clean_sessions"))
    elif section == SECTIONS[3]:
        page_models(read_csv("model_results"))
    elif section == SECTIONS[4]:
        page_explain(read_csv("feature_importance"))
    else:
        page_system(info, read_csv("threshold_table"))


main()
