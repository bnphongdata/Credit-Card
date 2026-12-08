"""Interactive Credit Card Fraud Bento Dashboard (Finexy / Calescence Layout).

Author: Bùi Nhất Phong (bnphongdata)
Design System: Pure #FFFFFF Bento Cards on #E9EDF4 Mist Canvas, Strong Soft Shadows, 2-Tone Blue & Charcoal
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

ACCENT_BLUE = "#4F6BED"
SOFT_BLUE = "#93B4F8"
INK_DARK = "#18181B"
INK_MUTED = "#71717A"
ALERT_CORAL = "#EF5350"
POSITIVE_GREEN = "#10B981"

st.set_page_config(
    page_title="FraudGuard BI | Bùi Nhất Phong",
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
        color: #18181B;
    }

    .stApp {
        background-color: #E9EDF4;
    }

    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(14px);
        border-right: 1px solid #E4E8F0;
        box-shadow: 4px 0 24px rgba(15, 23, 42, 0.05);
    }

    .top-pill-bar {
        background: #FFFFFF;
        border-radius: 999px;
        padding: 12px 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 18px;
        border: 1px solid rgba(255, 255, 255, 0.95);
        box-shadow: 0 12px 28px -6px rgba(15, 23, 42, 0.10), 0 4px 10px -2px rgba(15, 23, 42, 0.05);
    }

    .brand-pill {
        font-weight: 700;
        font-size: 1.02rem;
        color: #18181B;
    }

    .user-chip {
        background: #F4F6FA;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 0.84rem;
        font-weight: 600;
        color: #18181B;
    }

    .greeting-wrap {
        margin: 4px 4px 18px 4px;
    }

    .greeting-title {
        font-size: 1.65rem;
        font-weight: 700;
        color: #18181B;
        letter-spacing: -0.02em;
        margin: 0;
    }

    .greeting-sub {
        font-size: 0.92rem;
        color: #71717A;
        margin: 4px 0 0 0;
    }

    .bento-card {
        background: #FFFFFF;
        border-radius: 20px;
        padding: 18px 20px;
        border: 1px solid rgba(228, 232, 240, 0.9);
        box-shadow: 0 14px 32px -6px rgba(15, 23, 42, 0.11), 0 4px 12px -2px rgba(15, 23, 42, 0.05);
        margin-bottom: 14px;
    }

    .bento-hero {
        background: linear-gradient(135deg, #4F6BED 0%, #3B55D9 100%);
        border-radius: 20px;
        padding: 18px 20px;
        color: #FFFFFF;
        box-shadow: 0 16px 34px -6px rgba(79, 107, 237, 0.42), 0 6px 14px -2px rgba(79, 107, 237, 0.22);
        margin-bottom: 14px;
    }

    .card-label { font-size: 0.82rem; color: #71717A; font-weight: 500; }
    .bento-hero .card-label { color: #E0E7FF; }
    .card-val-lg { font-size: 1.95rem; font-weight: 700; color: #18181B; margin: 6px 0 10px 0; }
    .card-val { font-size: 1.48rem; font-weight: 700; color: #18181B; margin: 6px 0 8px 0; }
    .bento-hero .card-val { color: #FFFFFF; }

    .mini-row {
        display: flex;
        gap: 10px;
        margin-top: 12px;
    }
    .mini-box {
        flex: 1;
        background: #F4F6FA;
        border-radius: 14px;
        padding: 10px 12px;
    }
    .mini-box-lbl { font-size: 0.74rem; color: #71717A; font-weight: 600; }
    .mini-box-val { font-size: 0.98rem; color: #18181B; font-weight: 700; margin-top: 2px; }

    .pill-delta {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .pill-green { background: #DCFCE7; color: #15803D; }
    .pill-red { background: #FEE2E2; color: #DC2626; }
    .pill-gray { background: #F4F4F5; color: #52525B; }
    .pill-white { background: rgba(255, 255, 255, 0.22); color: #FFFFFF; }

    .prog-row { margin: 12px 0; }
    .prog-head { display: flex; justify-content: space-between; font-size: 0.84rem; font-weight: 600; color: #3F3F46; margin-bottom: 5px; }
    .prog-track { background: #EEF1F6; border-radius: 999px; height: 9px; overflow: hidden; }
    .prog-fill-blue { background: #4F6BED; height: 100%; border-radius: 999px; }
    .prog-fill-soft { background: #93B4F8; height: 100%; border-radius: 999px; }
    .prog-fill-dark { background: #18181B; height: 100%; border-radius: 999px; }

    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: #FFFFFF;
        padding: 6px;
        border-radius: 999px;
        box-shadow: 0 8px 22px -4px rgba(15, 23, 42, 0.08);
        width: fit-content;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 999px;
        padding: 7px 18px;
        font-weight: 600;
        color: #71717A;
    }
    .stTabs [aria-selected="true"] {
        background: #18181B !important;
        color: #FFFFFF !important;
    }

    div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] {
        background: #FFFFFF;
        border-radius: 20px;
        padding: 14px;
        border: 1px solid rgba(228, 232, 240, 0.9);
        box-shadow: 0 14px 32px -6px rgba(15, 23, 42, 0.11), 0 4px 12px -2px rgba(15, 23, 42, 0.05);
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


def _style_plotly(fig: go.Figure, title: str, height: int = 330) -> go.Figure:
    fig.update_layout(
        title={"text": title, "font": {"size": 14, "color": INK_DARK, "weight": 600}},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Plus Jakarta Sans, Segoe UI, sans-serif", "color": INK_MUTED},
        height=height,
        margin={"l": 32, "r": 20, "t": 44, "b": 32},
        xaxis={"showgrid": False, "zeroline": False},
        yaxis={
            "showgrid": True,
            "gridcolor": "#ECEFF5",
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
        st.markdown("### 🛡️ FraudGuard BI")
        dedup_mode = st.toggle("Loại bỏ dòng trùng lặp (1.081)", value=True)
        day_filter = st.multiselect("Chọn ngày dữ liệu", [1, 2], default=[1, 2])
        st.divider()
        st.markdown("#### Tham số tối ưu chi phí")
        ops_cost = st.number_input("Phí rà soát (€ / cảnh báo)", min_value=0.0, value=5.0, step=0.5)
        fp_cost = st.number_input("Phí báo nhầm (€ / GD)", min_value=0.0, value=2.5, step=0.5)
        tau = st.slider("Ngưỡng cảnh báo ML (τ)", min_value=0.05, max_value=0.99, value=0.95, step=0.01)

    st.markdown(
        """
        <div class="top-pill-bar">
            <div class="brand-pill">🛡️ FraudGuard Analytics</div>
            <div class="user-chip">Bùi Nhất Phong • bnphongdata</div>
        </div>
        <div class="greeting-wrap">
            <h1 class="greeting-title">Xin chào, Bùi Nhất Phong</h1>
            <p class="greeting-sub">Theo dõi dòng tiền thanh toán, cảnh báo gian lận thời gian thực và hiệu quả mô hình Ngày 2.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["Tổng quan", "Giả lập ngưỡng ML", "Chi tiết cảnh báo"])

    with tab1:
        # Row 1: Asymmetric Finexy-style 3-column Bento Grid
        col_left, col_mid, col_right = st.columns([1.15, 1.35, 1.35], gap="medium")

        with col_left:
            st.markdown(
                f"""
                <div class="bento-card">
                    <div class="card-label">Tổng giá trị thanh toán (48 giờ)</div>
                    <div class="card-val-lg">€{rec['gross_volume_eur']:,.0f}</div>
                    <span class="pill-delta pill-green">✓ {rec['bronze_rows']:,} giao dịch hợp lệ & gian lận</span>
                    <div class="mini-row">
                        <div class="mini-box">
                            <div class="mini-box-lbl">GD Duy Nhất</div>
                            <div class="mini-box-val">{rec['deduplicated_rows']:,}</div>
                        </div>
                        <div class="mini-box">
                            <div class="mini-box-lbl">Trùng Lặp</div>
                            <div class="mini-box-val">{rec['exact_duplicates_flagged']:,}</div>
                        </div>
                        <div class="mini-box">
                            <div class="mini-box-lbl">Thử €0,00</div>
                            <div class="mini-box-val">{zero_stats['zero_tx']:,}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_mid:
            m1, m2 = st.columns(2, gap="small")
            with m1:
                st.markdown(
                    f"""<div class="bento-hero">
                        <div class="card-label">Tiết kiệm ròng ML (τ*={opt['threshold']:.2f})</div>
                        <div class="card-val">€{opt['net_savings_eur']:,.0f}</div>
                        <span class="pill-delta pill-white">✓ Bắt {opt['recall']*100:.1f}% • Prec {opt['precision']*100:.1f}%</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"""<div class="bento-card">
                        <div class="card-label">Tỷ lệ gian lận chung</div>
                        <div class="card-val">{rec['fraud_count']/rec['bronze_rows']*10000:.2f} bps</div>
                        <span class="pill-delta pill-gray">Đêm: {night_stats['night_rate_bps']:.1f} bps</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m2:
                st.markdown(
                    f"""<div class="bento-card">
                        <div class="card-label">Tổng tiền gian lận</div>
                        <div class="card-val">€{rec['fraud_volume_eur']:,.0f}</div>
                        <span class="pill-delta pill-red">▲ {rec['fraud_count']} vụ</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"""<div class="bento-card">
                        <div class="card-label">Thử thẻ €0,00</div>
                        <div class="card-val">{zero_stats['zero_rate_bps']:.1f} bps</div>
                        <span class="pill-delta pill-red">▲ Gấp {zero_stats['relative_risk']:.1f}×</span>
                    </div>""",
                    unsafe_allow_html=True,
                )

        with col_right:
            t_df = tier.filter(pl.col("amount_tier_sk") > 0)
            fig_tier = go.Figure(
                go.Bar(
                    x=["€0", "€0–10", "€10–50", "€50–250", "€250–1k", ">€1k"],
                    y=t_df["fraud_rate_bps"].to_list(),
                    marker={
                        "color": [
                            ACCENT_BLUE if x in ("ZERO", "LARGE") else SOFT_BLUE
                            for x in t_df["amount_tier_id"].to_list()
                        ],
                        "cornerradius": 10,
                    },
                )
            )
            _style_plotly(fig_tier, "Tỷ lệ gian lận theo mức tiền (bps)", height=258)
            st.plotly_chart(fig_tier, use_container_width=True)

        # Row 2: Influency-style Progress Card + Wide 48h Trend Chart
        col_b1, col_b2 = st.columns([1.15, 2.7], gap="medium")
        with col_b1:
            st.markdown(
                """
                <div class="bento-card">
                    <div style="font-weight:700; font-size:1.02rem; color:#18181B; margin-bottom:12px;">
                        Tập trung thiệt hại & Hiệu quả ML
                    </div>
                    <div class="prog-row">
                        <div class="prog-head"><span>20% vụ lớn nhất chiếm tiền mất</span><span>82%</span></div>
                        <div class="prog-track"><div class="prog-fill-blue" style="width:82%"></div></div>
                    </div>
                    <div class="prog-row">
                        <div class="prog-head"><span>Giao dịch > €250 chiếm thiệt hại</span><span>74%</span></div>
                        <div class="prog-track"><div class="prog-fill-soft" style="width:74%"></div></div>
                    </div>
                    <div class="prog-row">
                        <div class="prog-head"><span>Độ chính xác ML tại τ* = 0,95</span><span>81%</span></div>
                        <div class="prog-track"><div class="prog-fill-dark" style="width:81%"></div></div>
                    </div>
                    <div class="prog-row">
                        <div class="prog-head"><span>Tỷ lệ bắt đúng vụ gian lận</span><span>74%</span></div>
                        <div class="prog-track"><div class="prog-fill-blue" style="width:74%"></div></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_b2:
            hr_f = hourly.filter(pl.col("day_num").is_in(day_filter))
            fig_hr = go.Figure()
            fig_hr.add_trace(
                go.Scatter(
                    x=hr_f["hour_index"].to_list(),
                    y=hr_f["fraud_rate_bps"].to_list(),
                    mode="lines+markers",
                    fill="tozeroy",
                    fillcolor="rgba(79, 107, 237, 0.12)",
                    line={"color": ACCENT_BLUE, "width": 3, "shape": "spline"},
                    marker={"size": 5, "color": INK_DARK},
                    name="Tỷ lệ (bps)",
                )
            )
            _style_plotly(fig_hr, "Diễn biến tỷ lệ gian lận qua 48 giờ (Giờ 0–47)", height=275)
            st.plotly_chart(fig_hr, use_container_width=True)

        st.caption(
            f"Chế độ đang xem: {'Đã loại trùng lặp (283.726 GD)' if dedup_mode else 'Toàn bộ sổ cái (284.807 GD)'}"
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
        total_ops = (tp + fp) * ops_cost
        total_fric = fp * fp_cost
        net_sav = prevented - total_ops - total_fric
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec_rate = tp / max(1, tp + fn)

        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric("Số cảnh báo", f"{tp + fp:,}", f"{(tp+fp)/len(y_true)*100:.2f}% lưu lượng")
        s2.metric("Độ chính xác", f"{prec*100:.1f}%", f"{tp} đúng / {fp} nhầm")
        s3.metric("Tỷ lệ bắt đúng", f"{rec_rate*100:.1f}%", f"Bỏ sót {fn} vụ")
        s4.metric("Tiền chặn được", f"€{prevented:,.2f}", "Ngày 2")
        s5.metric("Tiết kiệm ròng", f"€{net_sav:,.2f}", f"Chi phí €{total_ops + total_fric:,.2f}")

        col_l, col_r = st.columns(2)
        with col_l:
            top_feats = summary["hypothesis_testing"]["top_features_fdr"][:10]
            fig_ef = go.Figure(
                go.Bar(
                    y=[f["feature"] for f in top_feats],
                    x=[abs(f["cliffs_delta"]) for f in top_feats],
                    orientation="h",
                    marker={"color": ACCENT_BLUE, "cornerradius": 8},
                )
            )
            _style_plotly(fig_ef, "Top 10 biến phân tách mạnh nhất (|Cliff's Delta|)", height=340)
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
                    decreasing={"marker": {"color": ACCENT_BLUE}},
                    totals={"marker": {"color": INK_DARK}},
                    connector={"line": {"color": "#CBD5E1"}},
                )
            )
            _style_plotly(fig_kit, "Phân rã Kitagawa: Ngày 1 → Ngày 2 (bps)", height=340)
            st.plotly_chart(fig_kit, use_container_width=True)

    with tab3:
        flagged = (
            scored_d2.filter(pl.col("hgb_risk_score") >= tau)
            .sort("hgb_risk_score", descending=True)
            .head(100)
            .to_pandas()
        )
        st.dataframe(flagged, use_container_width=True, height=340)


if __name__ == "__main__":
    main()
