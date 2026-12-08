"""Interactive Credit Card Fraud Bento-Glassmorphism Dashboard (Vietnamese).

Author: Bùi Nhất Phong (bnphongdata)
Design System: Midnight Slate & Soft Coral + Bento 18px Glassmorphism + Diffused Shadows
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

SLATE_NAVY = "#2C4059"
OCEAN_TEAL = "#2D767F"
SOFT_CORAL = "#EA5455"
WARM_APRICOT = "#EF7B3E"
MINT_TEAL = "#49BEB6"
STEEL_BLUE = "#4A89AC"
SLATE_MUTED = "#64748B"

st.set_page_config(
    page_title="Giám Sát Gian Lận Thẻ Tín Dụng | Bùi Nhất Phong",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif !important;
        font-variant-numeric: tabular-nums;
        color: #1E293B;
    }

    .stApp {
        background:
            radial-gradient(circle at 12% 14%, rgba(172, 229, 246, 0.45) 0%, transparent 45%),
            radial-gradient(circle at 88% 18%, rgba(180, 242, 241, 0.42) 0%, transparent 45%),
            radial-gradient(circle at 68% 88%, rgba(250, 211, 206, 0.36) 0%, transparent 48%),
            #EEF2F6;
    }

    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.72);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border-right: 1px solid rgba(255, 255, 255, 0.9);
    }

    .bento-header {
        background: rgba(255, 255, 255, 0.78);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.92);
        border-radius: 18px;
        padding: 18px 22px;
        margin-bottom: 16px;
        box-shadow: 0 10px 30px -6px rgba(15, 23, 42, 0.06), 0 2px 6px rgba(15, 23, 42, 0.03);
    }

    .bento-title {
        font-size: 1.28rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 4px 0;
    }

    .bento-sub {
        font-size: 0.90rem;
        color: #64748B;
        margin: 0;
    }

    .kpi-glass {
        background: rgba(255, 255, 255, 0.78);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.92);
        border-radius: 18px;
        padding: 16px 18px;
        box-shadow: 0 10px 30px -6px rgba(15, 23, 42, 0.06), 0 2px 6px rgba(15, 23, 42, 0.03);
    }

    .kpi-hero {
        background: linear-gradient(135deg, #2D767F 0%, #1E6261 100%);
        border: 1px solid rgba(255, 255, 255, 0.35);
        border-radius: 18px;
        padding: 16px 18px;
        color: #FFFFFF;
        box-shadow: 0 14px 32px -6px rgba(45, 118, 127, 0.32);
    }

    .kpi-label { font-size: 0.80rem; color: #64748B; font-weight: 600; }
    .kpi-hero .kpi-label { color: #CCFBF1; }
    .kpi-value { font-size: 1.62rem; color: #0F172A; font-weight: 700; margin: 6px 0; }
    .kpi-hero .kpi-value { color: #FFFFFF; }

    .pill-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    .pill-coral { background: #FEF2F2; color: #DC2626; }
    .pill-teal { background: #ECFDF5; color: #047857; }
    .pill-slate { background: #F1F5F9; color: #475569; }
    .pill-hero { background: rgba(255, 255, 255, 0.22); color: #FFFFFF; }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(255, 255, 255, 0.65);
        padding: 6px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.9);
        width: fit-content;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 999px;
        padding: 6px 16px;
        font-weight: 600;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background: #2C4059 !important;
        color: #FFFFFF !important;
    }

    div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] {
        background: rgba(255, 255, 255, 0.80);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.92);
        border-radius: 18px;
        padding: 12px;
        box-shadow: 0 10px 30px -6px rgba(15, 23, 42, 0.05);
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


def _style_plotly(fig: go.Figure, title: str, height: int = 370) -> go.Figure:
    fig.update_layout(
        title={"text": title, "font": {"size": 14, "color": "#0F172A"}},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Plus Jakarta Sans, Segoe UI, sans-serif", "color": "#475569"},
        height=height,
        margin={"l": 36, "r": 24, "t": 48, "b": 36},
        xaxis={"showgrid": False, "zeroline": False},
        yaxis={
            "showgrid": True,
            "gridcolor": "#E2E8F0",
            "griddash": "dash",
            "zeroline": False,
        },
    )
    return fig


def main() -> None:
    summary, audit, hourly, tier, scored_d2 = load_artifacts()
    rec = audit["reconciliation"]
    opt = summary["temporal_modeling_day2_holdout"]["optimal_threshold_hgb"]
    zero_stats = summary["proportion_forensics"]["zero_amount_vs_nonzero"]
    night_stats = summary["proportion_forensics"]["night_vs_daytime"]

    with st.sidebar:
        st.markdown("### 🛡️ Bộ Lọc & Tham Số")
        st.caption("Tác giả: **Bùi Nhất Phong** (`bnphongdata`)")
        dedup_mode = st.toggle("Loại bỏ dòng trùng lặp (1.081 dòng)", value=True)
        day_filter = st.multiselect("Chọn ngày dữ liệu", [1, 2], default=[1, 2])
        st.divider()
        st.markdown("#### Giả định chi phí vận hành")
        ops_cost = st.number_input("Chi phí rà soát (€ / cảnh báo)", min_value=0.0, value=5.0, step=0.5)
        fp_cost = st.number_input("Chi phí báo nhầm (€ / GD)", min_value=0.0, value=2.5, step=0.5)
        tau = st.slider("Ngưỡng cảnh báo ML (τ)", min_value=0.05, max_value=0.99, value=0.95, step=0.01)

    st.markdown(
        f"""
        <div class="bento-header">
            <div class="bento-title">Giám Sát Rủi Ro Gian Lận Thẻ Tín Dụng</div>
            <p class="bento-sub">
                Trong <strong>{rec['bronze_rows']:,}</strong> giao dịch (<strong>€{rec['gross_volume_eur']:,.2f}</strong>),
                có <strong>{rec['fraud_count']}</strong> vụ gian lận gây thiệt hại <strong>€{rec['fraud_volume_eur']:,.2f}</strong>.
                Giao dịch €0,00 rủi ro gấp <strong>{zero_stats['relative_risk']:.1f}×</strong>, ban đêm gấp
                <strong>{night_stats['relative_risk']:.1f}×</strong> và ngưỡng ML <strong>τ* = {opt['threshold']:.2f}</strong>
                tiết kiệm ròng <strong>€{opt['net_savings_eur']:,.2f}</strong> trên Ngày 2.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f"""<div class="kpi-glass">
            <div class="kpi-label">Tổng giá trị thanh toán (48h)</div>
            <div class="kpi-value">€{rec['gross_volume_eur']:,.0f}</div>
            <span class="pill-badge pill-slate">{rec['bronze_rows']:,} GD ({rec['deduplicated_rows']:,} duy nhất)</span>
        </div>""",
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"""<div class="kpi-glass">
            <div class="kpi-label">Tổng tiền bị gian lận</div>
            <div class="kpi-value">€{rec['fraud_volume_eur']:,.2f}</div>
            <span class="pill-badge pill-coral">▲ {rec['fraud_count']} vụ ({rec['fraud_count']/rec['bronze_rows']*10000:.2f} bps)</span>
        </div>""",
        unsafe_allow_html=True,
    )
    c3.markdown(
        f"""<div class="kpi-glass">
            <div class="kpi-label">Rủi ro thử thẻ €0,00</div>
            <div class="kpi-value">{zero_stats['zero_rate_bps']:.1f} bps</div>
            <span class="pill-badge pill-coral">▲ Gấp {zero_stats['relative_risk']:.1f}× bình thường</span>
        </div>""",
        unsafe_allow_html=True,
    )
    c4.markdown(
        f"""<div class="kpi-hero">
            <div class="kpi-label">Tiết kiệm ròng ML Ngày 2 (τ*={opt['threshold']:.2f})</div>
            <div class="kpi-value">€{opt['net_savings_eur']:,.2f}</div>
            <span class="pill-badge pill-hero">✓ Chính xác {opt['precision']*100:.1f}% | Bắt {opt['recall']*100:.1f}%</span>
        </div>""",
        unsafe_allow_html=True,
    )

    st.write("")
    tab1, tab2, tab3 = st.tabs(
        ["1. Tổng Quan Rủi Ro", "2. Giả Lập Ngưỡng & Nguyên Nhân", "3. Danh Sách Cảnh Báo & Kiểm Toán"]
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
                    fillcolor="rgba(45, 118, 127, 0.14)",
                    line={"color": "rgba(255,255,255,0)"},
                    name="Wilson 95% CI",
                )
            )
            fig_hr.add_trace(
                go.Scatter(
                    x=hr_f["hour_index"].to_list(),
                    y=hr_f["fraud_rate_bps"].to_list(),
                    mode="lines+markers",
                    line={"color": OCEAN_TEAL, "width": 2.6, "shape": "spline"},
                    marker={"size": 5, "color": SLATE_NAVY},
                    name="Tỷ lệ (bps)",
                )
            )
            _style_plotly(fig_hr, "Tỷ lệ gian lận theo từng giờ (kèm khoảng tin cậy Wilson 95%)")
            fig_hr.update_xaxes(title_text="Giờ (0–23: Ngày 1, 24–47: Ngày 2)")
            fig_hr.update_yaxes(title_text="Tỷ lệ gian lận (bps)")
            st.plotly_chart(fig_hr, use_container_width=True)

        with col_b:
            t_df = tier.filter(pl.col("amount_tier_sk") > 0)
            colors = [
                SOFT_CORAL if x in ("ZERO", "HIGH_VALUE") else STEEL_BLUE
                for x in t_df["amount_tier_id"].to_list()
            ]
            fig_tier = go.Figure(
                go.Bar(
                    y=t_df["tier_label"].to_list(),
                    x=t_df["fraud_rate_bps"].to_list(),
                    orientation="h",
                    marker={"color": colors, "cornerradius": 8},
                    text=[f"{v:.1f} bps" for v in t_df["fraud_rate_bps"].to_list()],
                    textposition="outside",
                )
            )
            _style_plotly(fig_tier, "Tỷ lệ gian lận theo mức tiền giao dịch (bps)")
            fig_tier.update_yaxes(autorange="reversed")
            fig_tier.update_xaxes(title_text="Tỷ lệ gian lận (bps)")
            st.plotly_chart(fig_tier, use_container_width=True)

        st.caption(
            f"Chế độ dữ liệu đang chọn: {'Đã loại trùng lặp (283.726 GD)' if dedup_mode else 'Toàn bộ sổ cái (284.807 GD)'}."
        )

    with tab2:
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
        s1.metric("Số cảnh báo", f"{tp + fp:,}", f"{(tp+fp)/len(y_true)*100:.2f}% lưu lượng")
        s2.metric("Độ chính xác", f"{prec*100:.1f}%", f"{tp} đúng / {fp} nhầm")
        s3.metric("Tỷ lệ bắt đúng", f"{rec_rate*100:.1f}%", f"Bỏ sót {fn} vụ")
        s4.metric("Tiền chặn được", f"€{prevented:,.2f}", f"Bỏ lọt €{missed:,.2f}")
        s5.metric("Tiết kiệm ròng", f"€{net_sav:,.2f}", f"Chi phí €{total_ops + total_fric:,.2f}")

        col_l, col_r = st.columns(2)
        with col_l:
            top_feats = summary["hypothesis_testing"]["top_features_fdr"][:10]
            fig_ef = go.Figure(
                go.Bar(
                    y=[f["feature"] for f in top_feats],
                    x=[f["cliffs_delta"] for f in top_feats],
                    orientation="h",
                    marker={
                        "color": [SOFT_CORAL if f["cliffs_delta"] < 0 else OCEAN_TEAL for f in top_feats],
                        "cornerradius": 8,
                    },
                )
            )
            _style_plotly(fig_ef, "Top 10 biến phân biệt rõ nhất (Cliff's Delta, q < 0,001)", height=350)
            fig_ef.update_yaxes(autorange="reversed")
            st.plotly_chart(fig_ef, use_container_width=True)

        with col_r:
            kit = summary["kitagawa_mix_shift_day1_to_day2"]["by_amount_tier"]
            fig_kit = go.Figure(
                go.Waterfall(
                    x=["Ngày 1", "Giảm thực chất", "Lệch cơ cấu", "Ngày 2"],
                    measure=["absolute", "relative", "relative", "total"],
                    y=[
                        kit["agg_period_0_bps"],
                        kit["pure_rate_effect_bps"],
                        kit["mix_shift_effect_bps"],
                        0,
                    ],
                    increasing={"marker": {"color": SOFT_CORAL}},
                    decreasing={"marker": {"color": OCEAN_TEAL}},
                    totals={"marker": {"color": SLATE_NAVY}},
                    connector={"line": {"color": "#CBD5E1"}},
                )
            )
            _style_plotly(fig_kit, "Phân rã Kitagawa: Mức giảm tỷ lệ Ngày 1 → Ngày 2 (bps)", height=350)
            st.plotly_chart(fig_kit, use_container_width=True)

    with tab3:
        st.markdown(f"#### Giao dịch rủi ro cao nhất tại ngưỡng τ ≥ {tau:.2f} (Ngày 2)")
        flagged = (
            scored_d2.filter(pl.col("hgb_risk_score") >= tau)
            .sort("hgb_risk_score", descending=True)
            .head(100)
            .to_pandas()
        )
        st.dataframe(flagged, use_container_width=True, height=320)

        st.markdown("#### Kiểm toán đối soát kho dữ liệu Medallion")
        st.json(audit["quality_gates"])


if __name__ == "__main__":
    main()
