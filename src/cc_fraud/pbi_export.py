"""Export portable Gold Star Schema & analytical mart CSVs (UTF-8, en-US) for Power BI.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
OUTPUTS_DIR = PROJECT_ROOT / "reports" / "outputs"
PBI_DATA_DIR = PROJECT_ROOT / "bi" / "powerbi_project" / "data"


def export_pbi_csvs() -> dict[str, Path]:
    """Export compact, Power-BI-friendly Star Schema CSVs using en-US formatting."""
    PBI_DATA_DIR.mkdir(parents=True, exist_ok=True)
    db_path = GOLD_DIR / "credit_card_warehouse.duckdb"
    con = duckdb.connect(str(db_path), read_only=True)
    exported: dict[str, Path] = {}

    # 1. dim_date (contiguous unique dates for MarkAsDateTable)
    dim_date = pl.DataFrame(
        {
            "date_sk": [20130901, 20130902],
            "full_date": ["2013-09-01", "2013-09-02"],
            "day_num": [1, 2],
            "day_label_vi": ["Ngày 1 (01/09)", "Ngày 2 (02/09)"],
        }
    )
    p = PBI_DATA_DIR / "dim_date.csv"
    dim_date.write_csv(p)
    exported["dim_date"] = p

    # 2. dim_time_bucket (with Vietnamese labels)
    dim_time = pl.from_arrow(
        con.sql("""
            SELECT
                time_bucket_sk,
                hour_index,
                day_num,
                CASE
                    WHEN day_num = 1 THEN 'Ngày 1'
                    WHEN day_num = 2 THEN 'Ngày 2'
                    ELSE 'Không xác định'
                END AS day_label_vi,
                hour_of_day,
                CASE time_window
                    WHEN 'Night (00-05)' THEN 'Đêm (00-05)'
                    WHEN 'Morning (06-11)' THEN 'Sáng (06-11)'
                    WHEN 'Afternoon (12-17)' THEN 'Chiều (12-17)'
                    WHEN 'Evening (18-23)' THEN 'Tối (18-23)'
                    ELSE 'Không xác định'
                END AS time_window_vi,
                is_night_window,
                is_partial_hour
            FROM dim_time_bucket
            ORDER BY time_bucket_sk
        """).to_arrow_table()
    )
    p = PBI_DATA_DIR / "dim_time_bucket.csv"
    dim_time.write_csv(p)
    exported["dim_time_bucket"] = p

    # 3. dim_amount_tier (with Vietnamese labels)
    dim_tier = pl.from_arrow(
        con.sql("""
            SELECT
                amount_tier_sk,
                amount_tier_id,
                CASE amount_tier_id
                    WHEN 'ZERO' THEN '01. Zero-Auth (€0,00)'
                    WHEN 'MICRO' THEN '02. Vi mô (€0,01 - €10)'
                    WHEN 'SMALL' THEN '03. Nhỏ (€10,01 - €50)'
                    WHEN 'MEDIUM' THEN '04. Trung bình (€50,01 - €250)'
                    WHEN 'LARGE' THEN '05. Lớn (€250,01 - €1.000)'
                    WHEN 'HIGH_VALUE' THEN '06. Giá trị cao (> €1.000)'
                    ELSE '00. Không xác định'
                END AS tier_label_vi,
                min_eur,
                max_eur,
                sort_order
            FROM dim_amount_tier
            ORDER BY sort_order
        """).to_arrow_table()
    )
    p = PBI_DATA_DIR / "dim_amount_tier.csv"
    dim_tier.write_csv(p)
    exported["dim_amount_tier"] = p

    # 4. dim_risk_class
    dim_class = pl.from_arrow(
        con.sql("""
            SELECT
                class_sk,
                class_id,
                CASE class_id
                    WHEN 0 THEN 'Hợp lệ'
                    WHEN 1 THEN 'Gian lận xác nhận'
                    ELSE 'Không xác định'
                END AS class_label_vi,
                risk_severity
            FROM dim_risk_class
            ORDER BY class_sk
        """).to_arrow_table()
    )
    p = PBI_DATA_DIR / "dim_risk_class.csv"
    dim_class.write_csv(p)
    exported["dim_risk_class"] = p

    # 5. fact_transactions (compact structural & measure columns for fast Power BI import)
    fact_pbi = pl.from_arrow(
        con.sql("""
            SELECT
                f.tx_id,
                CASE WHEN dt.day_num = 1 THEN 20130901 ELSE 20130902 END AS date_sk,
                f.time_bucket_sk,
                f.amount_tier_sk,
                f.class_sk,
                ROUND(f.time_sec, 1) AS time_sec,
                ROUND(f.amount_eur, 2) AS amount_eur,
                ROUND(f.pca_l2_norm, 4) AS pca_l2_norm,
                f.is_fraud,
                f.is_exact_duplicate,
                CASE WHEN f.is_exact_duplicate THEN 'Bản ghi trùng lặp' ELSE 'Giao dịch duy nhất' END AS dup_status_vi,
                f.is_zero_amount
            FROM fact_transactions f
            JOIN dim_time_bucket dt ON f.time_bucket_sk = dt.time_bucket_sk
            ORDER BY f.tx_id
        """).to_arrow_table()
    )
    p = PBI_DATA_DIR / "fact_transactions.csv"
    fact_pbi.write_csv(p)
    exported["fact_transactions"] = p

    con.close()

    # 6. Analytical marts from analytics_summary.json & cfo_threshold_curve.parquet
    summary = json.loads((OUTPUTS_DIR / "analytics_summary.json").read_text(encoding="utf-8"))

    # 6a. mart_pca_effect_sizes (Top 10 discriminating features)
    top_feats = summary["hypothesis_testing"]["top_features_fdr"][:10]
    pca_df = pl.DataFrame(
        [
            {
                "rank": idx + 1,
                "feature_name": f["feature"],
                "cliffs_delta": round(float(f["cliffs_delta"]), 4),
                "abs_cliffs_delta": round(abs(float(f["cliffs_delta"])), 4),
                "effect_magnitude_vi": "Mạnh (Large)" if f["effect_magnitude"] == "large" else f["effect_magnitude"],
                "fraud_median": round(float(f["fraud_median"]), 3),
                "legit_median": round(float(f["legit_median"]), 3),
            }
            for idx, f in enumerate(top_feats)
        ]
    )
    p = PBI_DATA_DIR / "mart_pca_effect_sizes.csv"
    pca_df.write_csv(p)
    exported["mart_pca_effect_sizes"] = p

    # 6b. mart_kitagawa_decomposition
    kit = summary["kitagawa_mix_shift_day1_to_day2"]["by_amount_tier"]
    kit_df = pl.DataFrame(
        [
            {"step_order": 1, "step_label_vi": "01. Tỷ lệ Ngày 1", "bps_value": round(kit["agg_period_0_bps"], 2)},
            {"step_order": 2, "step_label_vi": "02. Pure Rate Effect", "bps_value": round(kit["pure_rate_effect_bps"], 2)},
            {"step_order": 3, "step_label_vi": "03. Mix-Shift Effect", "bps_value": round(kit["mix_shift_effect_bps"], 2)},
            {"step_order": 4, "step_label_vi": "04. Tỷ lệ Ngày 2", "bps_value": round(kit["agg_period_1_bps"], 2)},
        ]
    )
    p = PBI_DATA_DIR / "mart_kitagawa_decomposition.csv"
    kit_df.write_csv(p)
    exported["mart_kitagawa_decomposition"] = p

    # 6c. mart_cfo_threshold_curve
    curve_df = pl.read_parquet(OUTPUTS_DIR / "cfo_threshold_curve.parquet").sort("threshold")
    p = PBI_DATA_DIR / "mart_cfo_threshold_curve.csv"
    curve_df.write_csv(p)
    exported["mart_cfo_threshold_curve"] = p

    return exported


if __name__ == "__main__":
    out = export_pbi_csvs()
    for name, path in out.items():
        size_mb = path.stat().st_size / (1024 * 1024)
        print(f"{name}: {path} ({size_mb:.2f} MB)")
