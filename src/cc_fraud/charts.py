"""Publication-grade 200-DPI executive charts using Okabe-Ito & IBCS grammar.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
OUTPUTS_DIR = PROJECT_ROOT / "reports" / "outputs"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

# Colorblind-safe Okabe-Ito + Executive Navy/Slate palette
NAVY = "#1B365D"
BLUE = "#0072B2"
VERMILION = "#D55E00"
TEAL = "#009E73"
AMBER = "#E69F00"
SLATE = "#64748B"
LIGHT_SLATE = "#CBD5E1"
BG_SOFT = "#F8FAFC"


def _apply_clean_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
        }
    )


def _save(fig: plt.Figure, filename: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / filename
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def build_all_charts() -> list[Path]:
    """Generate and save all 6 executive diagnostic & modeling charts."""
    _apply_clean_style()
    summary = json.loads((OUTPUTS_DIR / "analytics_summary.json").read_text(encoding="utf-8"))
    hourly = pl.read_parquet(GOLD_DIR / "mart_hourly_fraud_summary.parquet").sort("hour_index")
    curve = pl.read_parquet(OUTPUTS_DIR / "cfo_threshold_curve.parquet").sort("threshold")
    fact = pl.read_parquet(GOLD_DIR / "fact_transactions.parquet").filter(
        ~pl.col("is_exact_duplicate")
    )

    paths: list[Path] = []
    paths.append(_chart_1_hourly(hourly, summary))
    paths.append(_chart_2_amount_tiers(summary))
    paths.append(_chart_3_distribution_and_lorenz(fact, summary))
    paths.append(_chart_4_pca_effect_sizes(summary))
    paths.append(_chart_5_kitagawa_and_models(summary))
    paths.append(_chart_6_cfo_savings(curve, summary))
    return paths


def _chart_1_hourly(hourly: pl.DataFrame, summary: dict) -> Path:
    hrs = hourly["hour_index"].to_numpy()
    tx = hourly["tx_count"].to_numpy()
    rate_bps = hourly["fraud_rate_bps"].to_numpy()
    lo_bps = hourly["wilson_ci_low_bps"].to_numpy()
    hi_bps = hourly["wilson_ci_high_bps"].to_numpy()
    night_mask = (hourly["hour_of_day"].to_numpy() <= 5)

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12, 7.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.35]}
    )

    # Top panel: Hourly Transaction Volume
    bar_colors = [NAVY if nm else LIGHT_SLATE for nm in night_mask]
    ax1.bar(hrs, tx, color=bar_colors, width=0.82, edgecolor="none")
    ax1.axvspan(-0.5, 5.5, color="#F1F5F9", alpha=0.8, zorder=0)
    ax1.axvspan(23.5, 29.5, color="#F1F5F9", alpha=0.8, zorder=0)
    ax1.axvspan(46.5, 47.5, color="#E2E8F0", alpha=0.9, zorder=0)
    ax1.axvline(23.5, color=SLATE, linestyle=":", linewidth=1.2)
    ax1.set_ylabel("Transactions / Hour")
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax1.set_ylim(0, max(tx) * 1.18)
    ax1.text(2.5, max(tx) * 1.04, "Day 1 Night (00-05)", ha="center", fontsize=8.5, color=NAVY)
    ax1.text(26.5, max(tx) * 1.04, "Day 2 Night (00-05)", ha="center", fontsize=8.5, color=NAVY)
    ax1.text(47.0, max(tx) * 0.62, "Hr 47\n(99.8%)", ha="center", fontsize=7.5, color=SLATE)

    # Bottom panel: Hourly Fraud Rate (bps) + Wilson 95% CI
    ax2.fill_between(hrs, lo_bps, hi_bps, color=BLUE, alpha=0.16, label="Wilson 95% CI")
    ax2.plot(hrs, rate_bps, color=BLUE, linewidth=2.0, marker="o", markersize=4, label="Fraud Rate (bps)")
    baseline_bps = (492 / 284807) * 10000.0
    ax2.axhline(
        baseline_bps,
        color=SLATE,
        linestyle="--",
        linewidth=1.2,
        label=f"48h Baseline ({baseline_bps:.1f} bps)",
    )
    ax2.axvline(23.5, color=SLATE, linestyle=":", linewidth=1.2)
    ax2.axvspan(-0.5, 5.5, color="#F1F5F9", alpha=0.6, zorder=0)
    ax2.axvspan(23.5, 29.5, color="#F1F5F9", alpha=0.6, zorder=0)

    # Highlight top non-overlapping MAD spike hours (Hr 2, Hr 26, Hr 28)
    spikes_by_hr = {sp["hour_index"]: sp for sp in summary["temporal_diagnostics"]["mad_fraud_rate_spikes"]}
    callout_cfg = [
        (2, (4.2, 165)),
        (26, (21.5, 248)),
        (28, (30.5, 165)),
    ]
    for h, (tx_pos, ty_pos) in callout_cfg:
        if h in spikes_by_hr:
            sp = spikes_by_hr[h]
            r = sp["fraud_rate_bps"]
            ax2.scatter([h], [r], color=VERMILION, s=65, zorder=5)
            ax2.annotate(
                f"Hr {h} ({r:.0f} bps, n={sp['fraud_count']})",
                xy=(h, r),
                xytext=(tx_pos, ty_pos),
                fontsize=8.2,
                fontweight="bold",
                color=VERMILION,
                arrowprops={"arrowstyle": "->", "color": VERMILION, "lw": 1.0},
            )

    ax2.set_xlabel("Elapsed Hour Index (0–23 = Day 1, 24–47 = Day 2)")
    ax2.set_ylabel("Fraud Rate (bps = 0.01%)")
    ax2.set_xlim(-0.8, 47.8)
    ax2.set_ylim(0, max(hi_bps) * 1.15)
    ax2.legend(loc="upper right", frameon=True, framealpha=0.9, fontsize=8.5)

    n_rr = summary["proportion_forensics"]["night_vs_daytime"]["relative_risk"]
    fig.suptitle(
        f"Night Clearing Hours (00–05) Carry {n_rr:.1f}× Higher Fraud Rate Despite Low Volume",
        fontsize=13.5,
        fontweight="bold",
        color=NAVY,
        x=0.06,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.06,
        0.935,
        "48-hour transaction ledger (n = 284,807) | Wilson 95% CI widens in low-volume night hours; Hr 47 = 99.8% complete",
        fontsize=9.5,
        color=SLATE,
        ha="left",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    return _save(fig, "fig1_hourly_volume_and_fraud_rate.png")


def _chart_2_amount_tiers(summary: dict) -> Path:
    tiers = summary["proportion_forensics"]["by_amount_tier"]
    labels = [
        f"{t['tier_label']}\n(n={t['fraud_count']}{'*' if t['low_sample_flag'] else ''})"
        for t in tiers
    ]
    rates = [t["fraud_rate_bps"] for t in tiers]
    err_lo = [max(0.0, t["fraud_rate_bps"] - t["wilson_ci_low_bps"]) for t in tiers]
    err_hi = [max(0.0, t["wilson_ci_high_bps"] - t["fraud_rate_bps"]) for t in tiers]

    tot_fvol = sum(t["fraud_volume_eur"] for t in tiers)
    tot_vol = sum(t["gross_volume_eur"] for t in tiers)
    fvol_share = [t["fraud_volume_eur"] / tot_fvol * 100.0 for t in tiers]
    vol_share = [t["gross_volume_eur"] / tot_vol * 100.0 for t in tiers]

    y = np.arange(len(tiers))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), sharey=True)

    colors_rate = [VERMILION if t["amount_tier_id"] in ("ZERO", "HIGH_VALUE") else SLATE for t in tiers]
    ax1.barh(y, rates, color=colors_rate, height=0.62, xerr=[err_lo, err_hi], ecolor="#334155", capsize=3)
    ax1.invert_yaxis()
    ax1.set_yticks(y, labels)
    ax1.set_xlabel("Fraud Incidence Rate (bps) with Wilson 95% CI")
    ax1.set_xlim(0, max(r + h for r, h in zip(rates, err_hi, strict=True)) * 1.25)
    for idx, (r, h) in enumerate(zip(rates, err_hi, strict=True)):
        ax1.text(r + h + 3.5, idx, f"{r:.1f} bps", va="center", fontsize=8.8, fontweight="bold", color="#1E293B")
    ax1.set_title("Incidence Rate Risk (Count Basis)", fontsize=10.5, color=NAVY, loc="left")

    # Right: Exposure share vs Volume share
    ax2.barh(y - 0.17, vol_share, height=0.32, color=LIGHT_SLATE, label="% of Gross Volume (EUR)")
    ax2.barh(y + 0.17, fvol_share, height=0.32, color=BLUE, label="% of Fraud Loss Exposure (EUR)")
    ax2.set_xlabel("Share of Portfolio EUR (%)")
    ax2.set_xlim(0, max(max(vol_share), max(fvol_share)) * 1.25)
    for idx, fv in enumerate(fvol_share):
        ax2.text(fv + 0.8, idx + 0.17, f"{fv:.1f}%", va="center", fontsize=8.5, fontweight="bold", color=BLUE)
    ax2.legend(loc="lower right", frameon=True, fontsize=8.5)
    ax2.set_title("Financial Loss Share vs. Volume Share", fontsize=10.5, color=NAVY, loc="left")

    z_rr = summary["proportion_forensics"]["zero_amount_vs_nonzero"]["relative_risk"]
    fig.suptitle(
        f"Zero-Auth (€0.00) Suffers {z_rr:.1f}× Fraud Incidence, While Medium/Large Tickets Drive Loss EUR",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        x=0.04,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.04,
        0.92,
        "Deduplicated stream (n = 283,726; 473 frauds) | * indicates low fraud count (n < 30); evaluate via Wilson 95% CI",
        fontsize=9,
        color=SLATE,
        ha="left",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    return _save(fig, "fig2_amount_tier_risk_and_exposure.png")


def _chart_3_distribution_and_lorenz(fact: pl.DataFrame, summary: dict) -> Path:
    legit_amt = fact.filter(pl.col("is_fraud") == 0)["amount_eur"].to_numpy()
    fraud_amt = fact.filter(pl.col("is_fraud") == 1)["amount_eur"].to_numpy()
    legit_log = np.log10(1.0 + legit_amt)
    fraud_log = np.log10(1.0 + fraud_amt)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2))

    # Left: Log10(1+Amount) Violin + Boxplot comparison
    parts = ax1.violinplot([legit_log, fraud_log], positions=[1, 2], showmedians=False, widths=0.65)
    for pc, col in zip(parts["bodies"], [LIGHT_SLATE, VERMILION], strict=True):
        pc.set_facecolor(col)
        pc.set_alpha(0.55)
        pc.set_edgecolor(NAVY)
    ax1.boxplot(
        [legit_log, fraud_log],
        positions=[1, 2],
        widths=0.2,
        patch_artist=True,
        boxprops={"facecolor": "white", "edgecolor": NAVY, "linewidth": 1.2},
        medianprops={"color": NAVY, "linewidth": 2.2},
        whiskerprops={"color": NAVY},
        capprops={"color": NAVY},
        showfliers=False,
    )
    ax1.set_xticks([1, 2], ["Legitimate\n(n = 283,253)", "Confirmed Fraud\n(n = 473)"])
    tick_vals = [0, 1, 10, 100, 1000, 10000]
    ax1.set_yticks([np.log10(1 + v) for v in tick_vals], [f"€{v:,}" for v in tick_vals])
    ax1.set_ylabel("Transaction Amount (Log10 Scale)")

    l_med = summary["distribution_forensics"]["legit_dedup"]["median"]
    l_mean = summary["distribution_forensics"]["legit_dedup"]["mean"]
    f_med = summary["distribution_forensics"]["fraud_dedup"]["median"]
    f_mean = summary["distribution_forensics"]["fraud_dedup"]["mean"]
    ax1.text(
        1.0,
        np.log10(1 + 2200) + 0.35,
        f"Med: €{l_med:.2f} | Mean: €{l_mean:.2f}",
        ha="center",
        fontsize=8.5,
        color=NAVY,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": LIGHT_SLATE},
    )
    ax1.text(
        2.0,
        np.log10(1 + 2200) + 0.35,
        f"Med: €{f_med:.2f} | Mean: €{f_mean:.2f}",
        ha="center",
        fontsize=8.5,
        fontweight="bold",
        color=VERMILION,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": VERMILION},
    )
    ax1.set_ylim(-0.2, 5.1)
    ax1.set_title("Bimodal Fraud Ticket Profile (Zero-Auth vs Large)", fontsize=10.5, color=NAVY, loc="left")

    # Right: Lorenz Curves for Concentration (Legit vs Fraud)
    for arr, label, col in [
        (legit_amt, f"Legitimate (Gini = {summary['distribution_forensics']['legit_dedup']['gini']:.3f})", SLATE),
        (fraud_amt, f"Confirmed Fraud (Gini = {summary['distribution_forensics']['fraud_dedup']['gini']:.3f})", VERMILION),
    ]:
        s = np.sort(arr)
        cum_pop = np.linspace(0, 100, s.size)
        cum_val = np.cumsum(s) / np.sum(s) * 100.0
        ax2.plot(cum_pop, cum_val, label=label, color=col, linewidth=2.2)

    ax2.plot([0, 100], [0, 100], linestyle="--", color="#94A3B8", label="Perfect Equality")
    top20 = summary["distribution_forensics"]["fraud_dedup"]["top_20pct_share"] * 100.0
    ax2.scatter([80], [100 - top20], color=VERMILION, zorder=5)
    ax2.annotate(
        f"Top 20% of frauds =\n{top20:.1f}% of fraud EUR",
        xy=(80, 100 - top20),
        xytext=(38, 32),
        fontsize=8.8,
        fontweight="bold",
        color=VERMILION,
        arrowprops={"arrowstyle": "->", "color": VERMILION},
    )
    ax2.set_xlabel("Cumulative % of Transactions (Lowest to Highest Amount)")
    ax2.set_ylabel("Cumulative % of EUR Volume")
    ax2.legend(loc="upper left", frameon=True, fontsize=8.5)
    ax2.set_title("Lorenz Concentration Curve (EUR Value)", fontsize=10.5, color=NAVY, loc="left")

    fig.suptitle(
        f"Fraud Median (€{f_med:.2f}) Sits Below Legitimate (€{l_med:.2f}), Yet Mean Is 1.4× Higher Due to Heavy Tail",
        fontsize=12.5,
        fontweight="bold",
        color=NAVY,
        x=0.04,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.04,
        0.92,
        f"Deduplicated stream | Skewness: Legit={summary['distribution_forensics']['legit_dedup']['skewness']:.1f}, Fraud={summary['distribution_forensics']['fraud_dedup']['skewness']:.1f} | Gini concentration > 0.72",
        fontsize=9,
        color=SLATE,
        ha="left",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    return _save(fig, "fig3_ticket_distribution_and_lorenz.png")


def _chart_4_pca_effect_sizes(summary: dict) -> Path:
    top_feats = summary["hypothesis_testing"]["top_features_fdr"][:10]
    feats = [f["feature"] for f in top_feats]
    deltas = [f["cliffs_delta"] for f in top_feats]
    mags = [f["effect_magnitude"] for f in top_feats]

    y = np.arange(len(feats))
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    colors = [VERMILION if d < 0 else BLUE for d in deltas]
    ax.barh(y, deltas, color=colors, height=0.62)
    ax.invert_yaxis()
    ax.axvline(0, color="#1E293B", linewidth=1.0)

    # Shade magnitude thresholds
    for thresh in (0.474, 0.33):
        ax.axvline(thresh, color=SLATE, linestyle=":", linewidth=0.9)
        ax.axvline(-thresh, color=SLATE, linestyle=":", linewidth=0.9)

    ax.set_yticks(y, [f"{ft} ({mg})" for ft, mg in zip(feats, mags, strict=True)])
    ax.set_xlabel("Cliff's Delta Non-Parametric Effect Size (Fraud vs. Legitimate)")
    ax.set_xlim(-1.05, 1.05)

    for idx, d in enumerate(deltas):
        offset = -0.03 if d < 0 else 0.03
        ha = "right" if d < 0 else "left"
        ax.text(d + offset, idx, f"{d:+.3f}", va="center", ha=ha, fontsize=8.8, fontweight="bold", color="#1E293B")

    fig.suptitle(
        "PCA Signals V14, V4, V11, V12 & PCA L2 Norm Deliver Large Effect Sizes (|δ| > 0.47, FDR q < 0.001)",
        fontsize=12.5,
        fontweight="bold",
        color=NAVY,
        x=0.04,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.04,
        0.92,
        "Mann-Whitney U + Cliff's Delta across 30 features with Benjamini-Hochberg FDR adjustment (deduplicated n = 283,726)",
        fontsize=9,
        color=SLATE,
        ha="left",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    return _save(fig, "fig4_pca_forensic_effect_sizes.png")


def _chart_5_kitagawa_and_models(summary: dict) -> Path:
    kit = summary["kitagawa_mix_shift_day1_to_day2"]["by_amount_tier"]
    r0 = kit["agg_period_0_bps"]
    pure = kit["pure_rate_effect_bps"]
    mix = kit["mix_shift_effect_bps"]
    r1 = kit["agg_period_1_bps"]

    models = summary["temporal_modeling_day2_holdout"]["models"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.2))

    # Left: Kitagawa Waterfall
    labels = ["Day 1\nFraud Rate", "Pure Rate\nEffect", "Amount-Tier\nMix-Shift", "Day 2\nFraud Rate"]
    bottoms = [0.0, min(r0, r0 + pure), min(r0 + pure, r1), 0.0]
    heights = [r0, abs(pure), abs(mix), r1]
    colors = [
        NAVY,
        TEAL if pure < 0 else VERMILION,
        TEAL if mix < 0 else AMBER,
        BLUE,
    ]
    x = np.arange(4)
    ax1.bar(x, heights, bottom=bottoms, color=colors, width=0.52)
    ax1.set_xticks(x, labels)
    ax1.set_ylabel("Fraud Rate (bps)")
    ax1.set_ylim(0, max(r0, r1, r0 + pure) * 1.28)
    vals_txt = [f"{r0:.2f}", f"{pure:+.2f}", f"{mix:+.2f}", f"{r1:.2f}"]
    tops = [r0, max(r0, r0 + pure), max(r0 + pure, r1), r1]
    for xi, top, txt in zip(x, tops, vals_txt, strict=True):
        ax1.text(xi, top + 0.5, f"{txt} bps", ha="center", fontsize=8.8, fontweight="bold", color="#1E293B")
    ax1.set_title("Kitagawa Mix-Shift: Day 1 → Day 2 Rate Drop", fontsize=10.5, color=NAVY, loc="left")

    # Right: Model PR-AUC & Recall@0.5% Alert Volume comparison
    m_names = [m["model"].replace(" (", "\n(") for m in models]
    pr_aucs = [m["pr_auc"] for m in models]
    rec_05 = [m["alert_budgets"]["top_0.5pct"]["recall"] * 100.0 for m in models]

    xm = np.arange(len(models))
    w = 0.34
    ax2.bar(xm - w / 2, [p * 100 for p in pr_aucs], width=w, color=NAVY, label="PR-AUC (%)")
    ax2.bar(xm + w / 2, rec_05, width=w, color=TEAL, label="Recall @ Top 0.5% Alerts (%)")
    ax2.set_xticks(xm, m_names)
    ax2.set_ylabel("Percentage (%)")
    ax2.set_ylim(0, 108)
    for xi, p, rec in zip(xm, pr_aucs, rec_05, strict=True):
        ax2.text(xi - w / 2, p * 100 + 2, f"{p:.3f}", ha="center", fontsize=8.5, fontweight="bold", color=NAVY)
        ax2.text(xi + w / 2, rec + 2, f"{rec:.1f}%", ha="center", fontsize=8.5, fontweight="bold", color=TEAL)
    ax2.legend(loc="upper left", frameon=True, fontsize=8.5)
    ax2.set_title("Day 2 Out-of-Time Holdout Model Benchmark", fontsize=10.5, color=NAVY, loc="left")

    best_pr = max(pr_aucs)
    fig.suptitle(
        f"Day 2 Rate Drop Is Pure Rate Effect (Not Mix-Shift); Supervised ML Reaches {best_pr:.3f} PR-AUC Out-of-Time",
        fontsize=12.5,
        fontweight="bold",
        color=NAVY,
        x=0.04,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.04,
        0.92,
        "Left: Kitagawa decomposition on deduplicated stream | Right: Day 1 Train -> Day 2 Holdout (zero future or duplicate leakage)",
        fontsize=9,
        color=SLATE,
        ha="left",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    return _save(fig, "fig5_kitagawa_mix_shift_and_pr_curve.png")


def _chart_6_cfo_savings(curve: pl.DataFrame, summary: dict) -> Path:
    thr = curve["threshold"].to_numpy()
    prev = curve["prevented_eur"].to_numpy()
    cost = curve["ops_cost_eur"].to_numpy() + curve["friction_cost_eur"].to_numpy()
    net = curve["net_savings_eur"].to_numpy()
    opt = summary["temporal_modeling_day2_holdout"]["optimal_threshold_hgb"]

    fig, ax = plt.subplots(figsize=(11, 5.4))
    ax.plot(thr, prev, color=BLUE, linewidth=2.0, label="Gross Fraud Loss Prevented (EUR)")
    ax.plot(thr, cost, color=VERMILION, linewidth=1.8, linestyle="--", label="Ops Review + FP Friction Cost (EUR)")
    ax.plot(thr, net, color=TEAL, linewidth=2.8, label="Net Economic Savings (EUR)")
    ax.axhline(0, color="#334155", linewidth=0.9)

    opt_t = opt["threshold"]
    opt_net = opt["net_savings_eur"]
    ax.axvline(opt_t, color=NAVY, linestyle=":", linewidth=1.5)
    ax.scatter([opt_t], [opt_net], color=NAVY, s=75, zorder=5)
    ax.annotate(
        (
            f"Optimal τ* = {opt_t:.2f}\n"
            f"Net Savings: €{opt_net:,.0f}\n"
            f"Alerts: {opt['alerts']:,} | Prec: {opt['precision']*100:.1f}% | Rec: {opt['recall']*100:.1f}%"
        ),
        xy=(opt_t, opt_net),
        xytext=(0.56, 72000),
        fontsize=9,
        fontweight="bold",
        color=NAVY,
        bbox={"boxstyle": "round,pad=0.4", "facecolor": BG_SOFT, "edgecolor": NAVY},
        arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 1.2},
    )

    ax.set_xlabel("HistGradientBoosting Decision Threshold (τ)")
    ax.set_ylabel("Day 2 Holdout Financial Impact (EUR)")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("€{x:,.0f}"))
    ax.set_xlim(0.05, 0.99)
    ax.legend(loc="upper right", frameon=True, fontsize=8.8)

    exp_eur = summary["temporal_modeling_day2_holdout"]["test_fraud_exposure_eur"]
    fig.suptitle(
        f"Optimal Threshold τ* = {opt_t:.2f} Delivers €{opt_net:,.0f} Net Day-2 Savings ({opt_net/exp_eur*100:.1f}% of Exposure)",
        fontsize=12.8,
        fontweight="bold",
        color=NAVY,
        x=0.04,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.04,
        0.92,
        f"Day 2 Out-of-Time Holdout (Exposure = €{exp_eur:,.2f}) | Cost model: €5.00 Ops Review / alert + €2.50 Friction / False Positive",
        fontsize=9,
        color=SLATE,
        ha="left",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    return _save(fig, "fig6_cfo_net_savings_optimization.png")


if __name__ == "__main__":
    generated = build_all_charts()
    for p in generated:
        print(f"Saved: {p}")
