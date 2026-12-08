"""Veteran-grade statistical forensics, Kitagawa mix-shift, and zero-leakage ML modeling.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np
import polars as pl
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tsa.stattools import acf

from cc_fraud.stats_helpers import (
    benjamini_hochberg_fdr,
    bootstrap_diff_ci,
    gini_coefficient,
    kitagawa_mix_shift,
    mad_modified_zscore,
    mann_whitney_with_effect,
    robust_summary,
    wilson_ci,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
OUTPUTS_DIR = PROJECT_ROOT / "reports" / "outputs"

OPS_REVIEW_COST_EUR = 5.0
FP_FRICTION_COST_EUR = 2.5


def _top_shares(values: np.ndarray) -> dict[str, float]:
    arr = np.sort(np.asarray(values, dtype=float))[::-1]
    total = float(np.sum(arr))
    if total <= 0 or arr.size == 0:
        return {"top_1pct_share": 0.0, "top_5pct_share": 0.0, "top_20pct_share": 0.0}
    n = arr.size
    return {
        "top_1pct_share": float(np.sum(arr[: max(1, int(0.01 * n))]) / total),
        "top_5pct_share": float(np.sum(arr[: max(1, int(0.05 * n))]) / total),
        "top_20pct_share": float(np.sum(arr[: max(1, int(0.20 * n))]) / total),
    }


def _cramers_v_from_contingency(table: np.ndarray) -> dict[str, float]:
    chi2, p_val, dof, _ = stats.chi2_contingency(table)
    n = float(np.sum(table))
    min_dim = max(1, min(table.shape) - 1)
    v = float(np.sqrt(chi2 / (n * min_dim))) if n > 0 else 0.0
    return {"chi2": float(chi2), "p_value": float(p_val), "dof": int(dof), "cramers_v": v}


def run_statistical_forensics(db_path: Path | None = None) -> dict:
    """Run distribution forensics, hypothesis tests, Kitagawa mix-shift, and time-series checks."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    if db_path is None:
        db_path = GOLD_DIR / "credit_card_warehouse.duckdb"

    con = duckdb.connect(str(db_path), read_only=True)
    df = pl.from_arrow(
        con.sql("""
            SELECT
                f.*,
                dt.day_num,
                dt.hour_index,
                dt.hour_of_day,
                dt.time_window,
                dt.is_night_window,
                dt.is_partial_hour,
                da.amount_tier_id,
                da.tier_label,
                da.sort_order
            FROM fact_transactions f
            JOIN dim_time_bucket dt ON f.time_bucket_sk = dt.time_bucket_sk
            JOIN dim_amount_tier da ON f.amount_tier_sk = da.amount_tier_sk
        """).to_arrow_table()
    )
    mart_hourly = pl.from_arrow(
        con.sql("SELECT * FROM mart_hourly_fraud_summary ORDER BY hour_index").to_arrow_table()
    )
    con.close()

    # Use deduplicated stream for formal inference so duplicate rows do not inflate degrees of freedom
    df_dedup = df.filter(~pl.col("is_exact_duplicate"))

    amt_all = df["amount_eur"].to_numpy()
    amt_legit = df_dedup.filter(pl.col("is_fraud") == 0)["amount_eur"].to_numpy()
    amt_fraud = df_dedup.filter(pl.col("is_fraud") == 1)["amount_eur"].to_numpy()
    amt_fraud_full = df.filter(pl.col("is_fraud") == 1)["amount_eur"].to_numpy()

    # 1. Distribution Forensics & Concentration
    _, amt_mad_outliers = mad_modified_zscore(amt_all, threshold=3.5)
    _, norm_mad_outliers = mad_modified_zscore(df["pca_l2_norm"].to_numpy(), threshold=3.5)

    dist_summary = {
        "overall_full": {
            **robust_summary(amt_all),
            "gini": gini_coefficient(amt_all),
            **_top_shares(amt_all),
            "mad_outlier_count": int(np.sum(amt_mad_outliers)),
            "mad_outlier_pct": float(np.mean(amt_mad_outliers) * 100.0),
            "pca_norm_mad_outlier_count": int(np.sum(norm_mad_outliers)),
        },
        "legit_dedup": {
            **robust_summary(amt_legit),
            "gini": gini_coefficient(amt_legit),
            **_top_shares(amt_legit),
        },
        "fraud_dedup": {
            **robust_summary(amt_fraud),
            "gini": gini_coefficient(amt_fraud),
            **_top_shares(amt_fraud),
        },
        "fraud_full": {
            **robust_summary(amt_fraud_full),
            "gini": gini_coefficient(amt_fraud_full),
        },
    }

    # 2. Hypothesis Testing: Fraud vs Legitimate (Mann-Whitney + Cliff's Delta + BH FDR)
    feature_cols = [f"V{i}" for i in range(1, 29)] + ["amount_eur", "pca_l2_norm"]
    legit_mask = (df_dedup["is_fraud"] == 0).to_numpy()
    fraud_mask = (df_dedup["is_fraud"] == 1).to_numpy()

    raw_tests = []
    for col in feature_cols:
        arr = df_dedup[col].to_numpy()
        res = mann_whitney_with_effect(arr[fraud_mask], arr[legit_mask])
        raw_tests.append(
            {
                "feature": col,
                "fraud_median": float(np.median(arr[fraud_mask])),
                "legit_median": float(np.median(arr[legit_mask])),
                **res,
            }
        )

    q_vals, rejected = benjamini_hochberg_fdr([t["p_value"] for t in raw_tests], alpha=0.05)
    for t, q, rej in zip(raw_tests, q_vals, rejected, strict=True):
        t["fdr_q_value"] = float(q)
        t["fdr_significant"] = bool(rej)
    raw_tests.sort(key=lambda x: abs(x["cliffs_delta"]), reverse=True)

    # Bootstrap 95% CI on Median & Mean Amount difference (Fraud - Legit)
    boot_median = bootstrap_diff_ci(amt_fraud, amt_legit, stat_fn=np.median, n_boot=2000, seed=42)
    boot_mean = bootstrap_diff_ci(amt_fraud, amt_legit, stat_fn=np.mean, n_boot=2000, seed=42)

    # 3. Proportion Forensics (Wilson 95% CI, Chi-Square, Relative Risk)
    # 3a. Zero-Amount vs Non-Zero
    z_fraud = int(df_dedup.filter(pl.col("is_zero_amount") & (pl.col("is_fraud") == 1)).height)
    z_total = int(df_dedup.filter(pl.col("is_zero_amount")).height)
    nz_fraud = int(df_dedup.filter((~pl.col("is_zero_amount")) & (pl.col("is_fraud") == 1)).height)
    nz_total = int(df_dedup.filter(~pl.col("is_zero_amount")).height)
    z_rate, z_lo, z_hi = wilson_ci(z_fraud, z_total)
    nz_rate, nz_lo, nz_hi = wilson_ci(nz_fraud, nz_total)
    zero_chi = _cramers_v_from_contingency(
        np.array([[z_fraud, z_total - z_fraud], [nz_fraud, nz_total - nz_fraud]])
    )

    # 3b. Night (00-05) vs Daytime (06-23)
    n_fraud = int(df_dedup.filter(pl.col("is_night_window") & (pl.col("is_fraud") == 1)).height)
    n_total = int(df_dedup.filter(pl.col("is_night_window")).height)
    d_fraud = int(df_dedup.filter((~pl.col("is_night_window")) & (pl.col("is_fraud") == 1)).height)
    d_total = int(df_dedup.filter(~pl.col("is_night_window")).height)
    n_rate, n_lo, n_hi = wilson_ci(n_fraud, n_total)
    d_rate, d_lo, d_hi = wilson_ci(d_fraud, d_total)
    night_chi = _cramers_v_from_contingency(
        np.array([[n_fraud, n_total - n_fraud], [d_fraud, d_total - d_fraud]])
    )

    # 3c. Exact Duplicates vs Unique
    dup_df = df.filter(pl.col("is_exact_duplicate"))
    dup_fraud = int(dup_df.filter(pl.col("is_fraud") == 1).height)
    dup_total = int(dup_df.height)
    uniq_fraud = int(df_dedup.filter(pl.col("is_fraud") == 1).height)
    uniq_total = int(df_dedup.height)
    dup_rate, dup_lo, dup_hi = wilson_ci(dup_fraud, dup_total)
    uniq_rate, uniq_lo, uniq_hi = wilson_ci(uniq_fraud, uniq_total)
    dup_chi = _cramers_v_from_contingency(
        np.array([[dup_fraud, dup_total - dup_fraud], [uniq_fraud, uniq_total - uniq_fraud]])
    )

    # 3d. Time Window & Amount Tier tables
    window_order = ["Night (00-05)", "Morning (06-11)", "Afternoon (12-17)", "Evening (18-23)"]
    window_stats = []
    window_cont = []
    for w in window_order:
        sub = df_dedup.filter(pl.col("time_window") == w)
        tot = int(sub.height)
        fr = int(sub.filter(pl.col("is_fraud") == 1).height)
        rate, lo, hi = wilson_ci(fr, tot)
        vol = float(sub["amount_eur"].sum())
        fvol = float(sub.filter(pl.col("is_fraud") == 1)["amount_eur"].sum())
        window_stats.append(
            {
                "time_window": w,
                "tx_count": tot,
                "fraud_count": fr,
                "fraud_rate_bps": rate * 10000.0,
                "wilson_ci_low_bps": lo * 10000.0,
                "wilson_ci_high_bps": hi * 10000.0,
                "gross_volume_eur": vol,
                "fraud_volume_eur": fvol,
                "low_sample_flag": fr < 30,
            }
        )
        window_cont.append([fr, tot - fr])
    window_chi = _cramers_v_from_contingency(np.array(window_cont))

    tier_stats = []
    tier_cont = []
    tier_rows = (
        df_dedup.group_by(["sort_order", "amount_tier_id", "tier_label"])
        .agg(
            pl.len().alias("tx_count"),
            pl.col("is_fraud").sum().alias("fraud_count"),
            pl.col("amount_eur").sum().alias("gross_volume_eur"),
            pl.col("amount_eur")
            .filter(pl.col("is_fraud") == 1)
            .sum()
            .fill_null(0.0)
            .alias("fraud_volume_eur"),
        )
        .sort("sort_order")
    )
    for r in tier_rows.iter_rows(named=True):
        tot = int(r["tx_count"])
        fr = int(r["fraud_count"])
        rate, lo, hi = wilson_ci(fr, tot)
        tier_stats.append(
            {
                **r,
                "fraud_rate_bps": rate * 10000.0,
                "wilson_ci_low_bps": lo * 10000.0,
                "wilson_ci_high_bps": hi * 10000.0,
                "fraud_value_share_bps": (r["fraud_volume_eur"] / r["gross_volume_eur"] * 10000.0)
                if r["gross_volume_eur"] > 0
                else 0.0,
                "low_sample_flag": fr < 30,
            }
        )
        tier_cont.append([fr, tot - fr])
    tier_chi = _cramers_v_from_contingency(np.array(tier_cont))

    # 4. Kitagawa Mix-Shift Decomposition (Day 1 -> Day 2) across Amount Tiers & Time Windows
    def _kitagawa_by(col: str, keys: list[str]) -> dict:
        d1 = df_dedup.filter(pl.col("day_num") == 1)
        d2 = df_dedup.filter(pl.col("day_num") == 2)
        w0, r0, w1, r1 = [], [], [], []
        for k in keys:
            s1 = d1.filter(pl.col(col) == k)
            s2 = d2.filter(pl.col(col) == k)
            n1, f1 = s1.height, int(s1["is_fraud"].sum())
            n2, f2 = s2.height, int(s2["is_fraud"].sum())
            w0.append(n1)
            r0.append(f1 / n1 if n1 > 0 else 0.0)
            w1.append(n2)
            r1.append(f2 / n2 if n2 > 0 else 0.0)
        res = kitagawa_mix_shift(w0, r0, w1, r1)
        # Convert to bps for crisp executive reporting
        return {f"{k}_bps": v * 10000.0 for k, v in res.items()}

    kitagawa_tier = _kitagawa_by(
        "amount_tier_id", ["ZERO", "MICRO", "SMALL", "MEDIUM", "LARGE", "HIGH_VALUE"]
    )
    kitagawa_window = _kitagawa_by("time_window", window_order)

    # 5. Time-Series Diurnal Rigor (ACF + MAD Spike Detection on 48 hourly buckets)
    hr_tx = mart_hourly["tx_count"].to_numpy().astype(float)
    hr_fr_bps = mart_hourly["fraud_rate_bps"].to_numpy().astype(float)
    acf_tx = acf(hr_tx, nlags=24, fft=False)
    acf_fr = acf(hr_fr_bps, nlags=24, fft=False)
    fr_mod_z, fr_spike_mask = mad_modified_zscore(hr_fr_bps, threshold=3.5)
    spike_hours = [
        {
            "hour_index": int(h),
            "hour_of_day": int(hod),
            "tx_count": int(tc),
            "fraud_count": int(fc),
            "fraud_rate_bps": float(rate),
            "mad_z": float(z),
        }
        for h, hod, tc, fc, rate, z, is_sp in zip(
            mart_hourly["hour_index"].to_list(),
            mart_hourly["hour_of_day"].to_list(),
            mart_hourly["tx_count"].to_list(),
            mart_hourly["fraud_count"].to_list(),
            hr_fr_bps.tolist(),
            fr_mod_z.tolist(),
            fr_spike_mask.tolist(),
            strict=True,
        )
        if is_sp
    ]

    # 6. Zero-Leakage Temporal Modeling (Day 1 Train -> Day 2 Deduplicated Holdout)
    model_results = _run_temporal_fraud_models(df_dedup)

    summary = {
        "distribution_forensics": dist_summary,
        "hypothesis_testing": {
            "top_features_fdr": raw_tests[:12],
            "all_features_fdr": raw_tests,
            "bootstrap_median_amount_diff": boot_median,
            "bootstrap_mean_amount_diff": boot_mean,
            "fdr_significant_count": int(sum(1 for t in raw_tests if t["fdr_significant"])),
        },
        "proportion_forensics": {
            "zero_amount_vs_nonzero": {
                "zero_tx": z_total,
                "zero_fraud": z_fraud,
                "zero_rate_bps": z_rate * 10000.0,
                "zero_wilson_ci_bps": [z_lo * 10000.0, z_hi * 10000.0],
                "nonzero_tx": nz_total,
                "nonzero_fraud": nz_fraud,
                "nonzero_rate_bps": nz_rate * 10000.0,
                "relative_risk": (z_rate / nz_rate) if nz_rate > 0 else 0.0,
                **zero_chi,
            },
            "night_vs_daytime": {
                "night_tx": n_total,
                "night_fraud": n_fraud,
                "night_rate_bps": n_rate * 10000.0,
                "night_wilson_ci_bps": [n_lo * 10000.0, n_hi * 10000.0],
                "daytime_tx": d_total,
                "daytime_fraud": d_fraud,
                "daytime_rate_bps": d_rate * 10000.0,
                "relative_risk": (n_rate / d_rate) if d_rate > 0 else 0.0,
                **night_chi,
            },
            "duplicates_vs_unique": {
                "dup_tx": dup_total,
                "dup_fraud": dup_fraud,
                "dup_rate_bps": dup_rate * 10000.0,
                "dup_wilson_ci_bps": [dup_lo * 10000.0, dup_hi * 10000.0],
                "unique_tx": uniq_total,
                "unique_fraud": uniq_fraud,
                "unique_rate_bps": uniq_rate * 10000.0,
                "relative_risk": (dup_rate / uniq_rate) if uniq_rate > 0 else 0.0,
                **dup_chi,
            },
            "by_time_window": window_stats,
            "time_window_chi2": window_chi,
            "by_amount_tier": tier_stats,
            "amount_tier_chi2": tier_chi,
        },
        "kitagawa_mix_shift_day1_to_day2": {
            "by_amount_tier": kitagawa_tier,
            "by_time_window": kitagawa_window,
        },
        "temporal_diagnostics": {
            "hourly_volume_acf_lag1": float(acf_tx[1]),
            "hourly_volume_acf_lag24": float(acf_tx[24]),
            "hourly_fraud_rate_acf_lag1": float(acf_fr[1]),
            "hourly_fraud_rate_acf_lag24": float(acf_fr[24]),
            "mad_fraud_rate_spikes": spike_hours,
        },
        "temporal_modeling_day2_holdout": model_results,
    }

    out_path = OUTPUTS_DIR / "analytics_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _run_temporal_fraud_models(df_dedup: pl.DataFrame) -> dict:
    """Train on Day 1 deduplicated stream and evaluate on Day 2 out-of-time holdout."""
    feat_cols = [f"V{i}" for i in range(1, 29)] + ["log1p_amount", "hour_of_day", "is_zero_amount"]
    train_df = df_dedup.filter(pl.col("day_num") == 1)
    test_df = df_dedup.filter(pl.col("day_num") == 2)

    X_train = train_df.select(feat_cols).to_numpy().astype(float)
    y_train = train_df["is_fraud"].to_numpy().astype(int)
    X_test = test_df.select(feat_cols).to_numpy().astype(float)
    y_test = test_df["is_fraud"].to_numpy().astype(int)
    amt_test = test_df["amount_eur"].to_numpy().astype(float)

    # Check VIF on standardized training features (subsample 50k legit + all fraud for speed)
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)
    rng = np.random.default_rng(42)
    sample_idx = rng.choice(X_train_s.shape[0], size=min(40000, X_train_s.shape[0]), replace=False)
    X_vif = X_train_s[sample_idx]
    vifs = [
        {"feature": col, "vif": float(variance_inflation_factor(X_vif, idx))}
        for idx, col in enumerate(feat_cols)
    ]
    max_vif = max(v["vif"] for v in vifs)

    # Model 1: Unsupervised PCA L2 Norm
    pca_scores = test_df["pca_l2_norm"].to_numpy().astype(float)

    # Model 2: L2-Regularized Logistic Regression
    lr = LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced", random_state=42)
    lr.fit(X_train_s, y_train)
    lr_probs = lr.predict_proba(X_test_s)[:, 1]

    # Model 3: HistGradientBoostingClassifier (with class imbalance sample weights)
    pos_weight = float(np.sum(y_train == 0)) / max(1, int(np.sum(y_train == 1)))
    sample_w = np.where(y_train == 1, pos_weight, 1.0)
    hgb = HistGradientBoostingClassifier(
        max_iter=200,
        max_depth=5,
        learning_rate=0.05,
        min_samples_leaf=30,
        l2_regularization=1.0,
        random_state=42,
    )
    hgb.fit(X_train, y_train, sample_weight=sample_w)
    hgb_probs = hgb.predict_proba(X_test)[:, 1]

    def _eval_scores(name: str, scores: np.ndarray) -> dict:
        pr_auc = float(average_precision_score(y_test, scores))
        roc_auc = float(roc_auc_score(y_test, scores))
        order = np.argsort(scores)[::-1]
        y_sorted = y_test[order]
        amt_sorted = amt_test[order]
        total_fraud = max(1, int(np.sum(y_test)))
        total_fraud_eur = max(1e-6, float(np.sum(amt_test[y_test == 1])))
        n_test = y_test.size

        budget_metrics = {}
        for pct in (0.001, 0.005, 0.01):
            k = max(1, int(round(pct * n_test)))
            tp = int(np.sum(y_sorted[:k]))
            captured_eur = float(np.sum(amt_sorted[:k][y_sorted[:k] == 1]))
            budget_metrics[f"top_{pct*100:.1f}pct"] = {
                "alerts": k,
                "tp": tp,
                "precision": float(tp / k),
                "recall": float(tp / total_fraud),
                "value_capture_pct": float(captured_eur / total_fraud_eur * 100.0),
            }
        return {"model": name, "pr_auc": pr_auc, "roc_auc": roc_auc, "alert_budgets": budget_metrics}

    eval_pca = _eval_scores("Unsupervised PCA L2 Norm", pca_scores)
    eval_lr = _eval_scores("Logistic Regression (Balanced)", lr_probs)
    eval_hgb = _eval_scores("HistGradientBoosting (Cost-Weighted)", hgb_probs)

    # CFO Cost-Sensitivity Curve for HistGradientBoosting (best non-linear risk score)
    thresholds = np.round(np.linspace(0.05, 0.99, 95), 2)
    curve_rows = []
    day2_fraud_eur = float(np.sum(amt_test[y_test == 1]))
    for tau in thresholds:
        pred = hgb_probs >= tau
        tp = int(np.sum(pred & (y_test == 1)))
        fp = int(np.sum(pred & (y_test == 0)))
        fn = int(np.sum((~pred) & (y_test == 1)))
        prevented_eur = float(np.sum(amt_test[pred & (y_test == 1)]))
        missed_eur = float(np.sum(amt_test[(~pred) & (y_test == 1)]))
        ops_cost = (tp + fp) * OPS_REVIEW_COST_EUR
        friction_cost = fp * FP_FRICTION_COST_EUR
        net_savings = prevented_eur - ops_cost - friction_cost
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / max(1, tp + fn)
        curve_rows.append(
            {
                "threshold": float(tau),
                "alerts": tp + fp,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "precision": float(precision),
                "recall": float(recall),
                "prevented_eur": round(prevented_eur, 2),
                "missed_eur": round(missed_eur, 2),
                "ops_cost_eur": round(ops_cost, 2),
                "friction_cost_eur": round(friction_cost, 2),
                "net_savings_eur": round(net_savings, 2),
            }
        )

    curve_df = pl.DataFrame(curve_rows)
    curve_df.write_parquet(OUTPUTS_DIR / "cfo_threshold_curve.parquet")
    curve_df.write_csv(OUTPUTS_DIR / "cfo_threshold_curve.csv")

    best_row = max(curve_rows, key=lambda r: r["net_savings_eur"])

    # Export Day 2 scored sample + feature importances (permutation or correlation proxy) for BI
    scored_day2 = test_df.select(
        ["tx_id", "hour_index", "hour_of_day", "time_window", "amount_tier_id", "amount_eur", "is_fraud"]
    ).with_columns(
        pl.Series("hgb_risk_score", np.round(hgb_probs, 6)),
        pl.Series("lr_risk_score", np.round(lr_probs, 6)),
    )
    scored_day2.write_parquet(OUTPUTS_DIR / "day2_scored_holdout.parquet", compression="zstd")

    # 90-day 15% Randomized Holdout / Shadow Experiment MDE sizing (on Day 2 baseline fraud rate)
    p_base = float(np.mean(y_test))
    n_day = int(test_df.height)
    # 14-day shadow/A-B test with 15% holdout vs 85% treatment -> ~296k treatment vs ~52k holdout/day*14
    n_ctrl_14d = int(0.15 * n_day * 14)
    n_treat_14d = int(0.85 * n_day * 14)
    se = np.sqrt(p_base * (1.0 - p_base) * (1.0 / n_ctrl_14d + 1.0 / n_treat_14d))
    mde_abs = 2.80 * se  # alpha=0.05 (1.96) + power=80% (0.84)

    return {
        "train_rows_day1_dedup": int(train_df.height),
        "train_frauds_day1_dedup": int(np.sum(y_train)),
        "test_rows_day2_dedup": int(test_df.height),
        "test_frauds_day2_dedup": int(np.sum(y_test)),
        "test_fraud_exposure_eur": round(day2_fraud_eur, 2),
        "max_vif": round(float(max_vif), 3),
        "models": [eval_pca, eval_lr, eval_hgb],
        "cfo_cost_assumptions": {
            "ops_review_cost_eur": OPS_REVIEW_COST_EUR,
            "fp_friction_cost_eur": FP_FRICTION_COST_EUR,
        },
        "optimal_threshold_hgb": best_row,
        "experiment_sizing_14d_15pct_holdout": {
            "control_tx_14d": n_ctrl_14d,
            "treatment_tx_14d": n_treat_14d,
            "baseline_fraud_rate_bps": round(p_base * 10000.0, 2),
            "mde_80pct_power_bps": round(float(mde_abs * 10000.0), 2),
        },
    }


if __name__ == "__main__":
    res = run_statistical_forensics()
    print(json.dumps(res["temporal_modeling_day2_holdout"], indent=2))
