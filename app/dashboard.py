"""Interactive Credit Card Fraud Risk & CFO Cost-Optimization Dashboard.

Author: Bùi Nhất Phong (bnphongdata)
Design System: Dashboard Design Mastery (60-30-10 Canvas, Okabe-Ito, Martini Glass)
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import polars as pl
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
OUTPUTS_DIR = PROJECT_ROOT / "reports" / "outputs"

NAVY = "#1B365D"
BLUE = "#0072B2"
VERMILION = "#D55E00"
TEAL = "#009E73"
AMBER = "#E69F00"
SLATE = "#64748B"

st.set_page_config(
    page_title="Credit Card Fraud Risk Intelligence | Bùi Nhất Phong",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #F8FAFC; }
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .kpi-label { font-size: 0.78rem; color: #64748B; font-weight: 600; text-transform: uppercase; }
    .kpi-value { font-size: 1.55rem; color: #1B365D; font-weight: 700; margin: 4px 0; }
    .kpi-delta { font-size: 0.80rem; font-weight: 600; }
    .bluf-banner {
        background-color: #1B365D;
        color: #FFFFFF;
        padding: 14px 18px;
        border-radius: 8px;
        margin-bottom: 14px;
        font-size: 0.96rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_artifacts() -> tuple[dict, dict, pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    summary = json.loads((OUTPUTS_DIR / "analytics_summary.json").read_text(encoding="utf-8"))
    audit = json.loads((OUTPUTS_DIR / "data_quality_audit.json").read_text(encoding="utf-8"))
    hourly = pl.read_parquet(GOLD_DIR / "mart_hourly_fraud_summary.parquet").sort("hour_index")
    tier = pl.read_parquet(GOLD_DIR / "mart_amount_tier_summary.parquet").sort("sort_order")
    scored_d2 = pl.read_parquet(OUTPUTS_DIR / "day2_scored_holdout.parquet")
    return summary, audit, hourly, tier, scored_d2


def main() -> None:
    summary, audit, hourly, tier, scored_d2 = load_artifacts()
    rec = audit["reconciliation"]
    opt = summary["temporal_modeling_day2_holdout"]["optimal_threshold_hgb"]
    zero_stats = summary["proportion_forensics"]["zero_amount_vs_nonzero"]
    night_stats = summary["proportion_forensics"]["night_vs_daytime"]

    # Sidebar Global Controls
    with st.sidebar:
        st.title("🛡️ Risk Controls")
        st.caption("Author: **Bùi Nhất Phong** (`bnphongdata`)")
        dedup_mode = st.toggle("Exclude Exact Duplicates (1,081 rows)", value=True)
        day_filter = st.multiselect("Day Window", [1, 2], default=[1, 2])
        st.divider()
        st.subheader("CFO Unit Cost Assumptions")
        ops_cost = st.number_input("Ops Review Cost (€ / Alert)", min_value=0.0, value=5.0, step=0.5)
        fp_cost = st.number_input("Customer Friction (€ / FP)", min_value=0.0, value=2.5, step=0.5)
        tau = st.slider("Alert Threshold (τ)", min_value=0.05, max_value=0.99, value=0.95, step=0.01)

    st.markdown(
        f"""
        <div class="bluf-banner">
            <strong>BLUF Executive Takeaway:</strong> Across <strong>{rec['bronze_rows']:,}</strong> card clearing
            transactions (<strong>€{rec['gross_volume_eur']:,.2f}</strong>), <strong>{rec['fraud_count']}</strong>
            frauds generated <strong>€{rec['fraud_volume_eur']:,.2f}</strong> in direct loss exposure.
            Zero-Auth (€0.00) pings carry <strong>{zero_stats['relative_risk']:.1f}×</strong> baseline risk, Night hours (00–05)
            carry <strong>{night_stats['relative_risk']:.1f}×</strong> risk, and cost-weighted ML at <strong>τ* = {opt['threshold']:.2f}</strong>
            captures <strong>{opt['recall']*100:.1f}%</strong> of Day-2 fraud with only <strong>{opt['alerts']}</strong> alerts
            (<strong>€{opt['net_savings_eur']:,.2f}</strong> net savings).
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Top KPI Strip
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f"""<div class="kpi-card"><div class="kpi-label">Gross Volume (48h)</div>
        <div class="kpi-value">€{rec['gross_volume_eur']:,.0f}</div>
        <div class="kpi-delta" style="color:{SLATE};">{rec['bronze_rows']:,} tx ({rec['deduplicated_rows']:,} unique)</div></div>""",
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"""<div class="kpi-card"><div class="kpi-label">Fraud Loss Exposure</div>
        <div class="kpi-value">€{rec['fraud_volume_eur']:,.2f}</div>
        <div class="kpi-delta" style="color:{VERMILION};">▲ {rec['fraud_count']} frauds ({rec['fraud_count']/rec['bronze_rows']*10000:.2f} bps)</div></div>""",
        unsafe_allow_html=True,
    )
    c3.markdown(
        f"""<div class="kpi-card"><div class="kpi-label">Zero-Auth (€0.00) Risk</div>
        <div class="kpi-value">{zero_stats['zero_rate_bps']:.1f} bps</div>
        <div class="kpi-delta" style="color:{VERMILION};">▲ {zero_stats['relative_risk']:.1f}× vs funded tx (p &lt; 1e-34)</div></div>""",
        unsafe_allow_html=True,
    )
    c4.markdown(
        f"""<div class="kpi-card"><div class="kpi-label">Day-2 Net ML Savings (τ*={opt['threshold']:.2f})</div>
        <div class="kpi-value">€{opt['net_savings_eur']:,.2f}</div>
        <div class="kpi-delta" style="color:{TEAL};">▲ {opt['precision']*100:.1f}% Precision | {opt['recall']*100:.1f}% Recall</div></div>""",
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(
        ["1. Executive Overview", "2. Forensics & CFO Simulator", "3. Alert Queue & Data Audit"]
    )

    with tab1:
        hr_f = hourly.filter(pl.col("day_num").is_in(day_filter))
        col_a, col_b = st.columns(2)

        with col_a:
            fig_hr = go.Figure()
            fig_hr.add_trace(
                go.Scatter(
                    x=hr_f["hour_index"].to_list() + hr_f["hour_index"].to_list()[::-1],
                    y=hr_f["wilson_ci_high_bps"].to_list() + hr_f["wilson_ci_low_bps"].to_list()[::-1],
                    fill="toself",
                    fillcolor="rgba(0, 114, 178, 0.15)",
                    line={"color": "rgba(255,255,255,0)"},
                    name="Wilson 95% CI",
                )
            )
            fig_hr.add_trace(
                go.Scatter(
                    x=hr_f["hour_index"].to_list(),
                    y=hr_f["fraud_rate_bps"].to_list(),
                    mode="lines+markers",
                    line={"color": BLUE, "width": 2.5},
                    name="Fraud Rate (bps)",
                )
            )
            fig_hr.update_layout(
                title="Hourly Fraud Rate (bps) with Wilson 95% CI",
                xaxis_title="Hour Index (0–47)",
                yaxis_title="Fraud Rate (bps)",
                template="plotly_white",
                height=380,
                margin={"l": 40, "r": 20, "t": 50, "b": 40},
            )
            st.plotly_chart(fig_hr, use_container_width=True)

        with col_b:
            t_df = tier.filter(pl.col("amount_tier_sk") > 0)
            rate_col = "fraud_rate_bps"
            fig_tier = go.Figure()
            fig_tier.add_trace(
                go.Bar(
                    y=t_df["tier_label"].to_list(),
                    x=t_df[rate_col].to_list(),
                    orientation="h",
                    marker_color=[VERMILION if x in ("ZERO", "HIGH_VALUE") else SLATE for x in t_df["amount_tier_id"].to_list()],
                    text=[f"{v:.1f} bps" for v in t_df[rate_col].to_list()],
                    textposition="outside",
                )
            )
            fig_tier.update_layout(
                title="Fraud Incidence Rate by Ticket Tier (bps)",
                xaxis_title="Fraud Rate (bps)",
                yaxis={"autorange": "reversed"},
                template="plotly_white",
                height=380,
                margin={"l": 40, "r": 40, "t": 50, "b": 40},
            )
            st.plotly_chart(fig_tier, use_container_width=True)

        st.caption(
            f"Stream mode active in sidebar: {'Deduplicated (283,726)' if dedup_mode else 'Full Ledger (284,807)'}."
        )

    with tab2:
        st.subheader("Interactive CFO Cost-Sensitivity Simulator (Day 2 Out-of-Time Holdout)")
        scores = scored_d2["hgb_risk_score"].to_numpy()
        y_true = scored_d2["is_fraud"].to_numpy()
        amt = scored_d2["amount_eur"].to_numpy()

        pred = scores >= tau
        tp = int(np.sum(pred & (y_true == 1)))
        fp = int(np.sum(pred & (y_true == 0)))
        fn = int(np.sum((~pred) & (y_true == 1)))
        prevented = float(np.sum(amt[pred & (y_true == 1)]))
        missed = float(np.sum(amt[(~pred) & (y_true == 1)]))
        total_ops = (tp + fp) * ops_cost
        total_fric = fp * fp_cost
        net_sav = prevented - total_ops - total_fric
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec_rate = tp / max(1, tp + fn)

        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric("Alerts Triggered", f"{tp + fp:,}", f"{(tp+fp)/len(y_true)*100:.2f}% volume")
        s2.metric("Precision", f"{prec*100:.1f}%", f"{tp} TP / {fp} FP")
        s3.metric("Fraud Recall", f"{rec_rate*100:.1f}%", f"{fn} missed")
        s4.metric("Fraud Prevented", f"€{prevented:,.2f}", f"Missed €{missed:,.2f}")
        s5.metric("Net Economic Savings", f"€{net_sav:,.2f}", f"Costs €{total_ops + total_fric:,.2f}")

        col_l, col_r = st.columns(2)
        with col_l:
            top_feats = summary["hypothesis_testing"]["top_features_fdr"][:10]
            fig_ef = go.Figure(
                go.Bar(
                    y=[f["feature"] for f in top_feats],
                    x=[f["cliffs_delta"] for f in top_feats],
                    orientation="h",
                    marker_color=[VERMILION if f["cliffs_delta"] < 0 else BLUE for f in top_feats],
                )
            )
            fig_ef.update_layout(
                title="Top 10 Fraud Signals by Cliff's Delta (FDR q < 0.001)",
                yaxis={"autorange": "reversed"},
                xaxis_title="Cliff's Delta",
                template="plotly_white",
                height=360,
            )
            st.plotly_chart(fig_ef, use_container_width=True)

        with col_r:
            kit = summary["kitagawa_mix_shift_day1_to_day2"]["by_amount_tier"]
            fig_kit = go.Figure(
                go.Waterfall(
                    x=["Day 1 Rate", "Pure Rate Effect", "Mix-Shift Effect", "Day 2 Rate"],
                    measure=["absolute", "relative", "relative", "total"],
                    y=[
                        kit["agg_period_0_bps"],
                        kit["pure_rate_effect_bps"],
                        kit["mix_shift_effect_bps"],
                        0,
                    ],
                    connector={"line": {"color": SLATE}},
                )
            )
            fig_kit.update_layout(
                title="Kitagawa Mix-Shift: Day 1 → Day 2 Rate Drop (bps)",
                yaxis_title="Fraud Rate (bps)",
                template="plotly_white",
                height=360,
            )
            st.plotly_chart(fig_kit, use_container_width=True)

    with tab3:
        st.subheader(f"Top Flagged Transactions at τ ≥ {tau:.2f} (Day 2 Holdout)")
        flagged = (
            scored_d2.filter(pl.col("hgb_risk_score") >= tau)
            .sort("hgb_risk_score", descending=True)
            .head(100)
            .to_pandas()
        )
        st.dataframe(flagged, use_container_width=True, height=320)

        st.subheader("Medallion Reconciliation & Data Quality Gates")
        st.json(audit["quality_gates"])


if __name__ == "__main__":
    main()
