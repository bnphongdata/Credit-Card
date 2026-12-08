"""Medallion ETL Pipeline (Bronze -> Silver -> Gold Star Schema) for Credit Card Fraud.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import polars as pl

from cc_fraud.stats_helpers import wilson_ci

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_CSV = PROJECT_ROOT / "creditcard.csv" / "creditcard.csv"
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"
SILVER_DIR = PROJECT_ROOT / "data" / "silver"
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
DOCS_DIR = PROJECT_ROOT / "docs"
OUTPUTS_DIR = PROJECT_ROOT / "reports" / "outputs"


def _ensure_dirs() -> None:
    for d in (BRONZE_DIR, SILVER_DIR, GOLD_DIR, DOCS_DIR, OUTPUTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def build_bronze(raw_csv: Path = DEFAULT_RAW_CSV) -> Path:
    """Ingest raw CSV into immutable ZSTD-compressed Bronze Parquet with audit columns."""
    if not raw_csv.exists():
        raise FileNotFoundError(f"Raw dataset not found at: {raw_csv}")

    _ensure_dirs()
    ingested_at = datetime.now(UTC).isoformat(timespec="seconds")
    batch_id = f"batch_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"

    schema_overrides = {
        "Time": pl.Float64,
        "Amount": pl.Float64,
        "Class": pl.Int8,
        **{f"V{i}": pl.Float64 for i in range(1, 29)},
    }

    df = (
        pl.read_csv(raw_csv, schema_overrides=schema_overrides)
        .with_row_index("_tx_row_num", offset=1)
        .with_columns(
            pl.lit(ingested_at).alias("_ingested_at"),
            pl.lit(raw_csv.name).alias("_source_file"),
            pl.lit(batch_id).alias("_batch_id"),
        )
    )

    bronze_path = BRONZE_DIR / "transactions_bronze.parquet"
    df.write_parquet(bronze_path, compression="zstd", compression_level=3)
    return bronze_path


def build_silver(bronze_path: Path) -> Path:
    """Standardize types, flag exact duplicates, engineer domain features, and write Silver."""
    silver_path = SILVER_DIR / "transactions_silver.parquet"
    v_cols = ", ".join(f"V{i}" for i in range(1, 29))
    v_sq_sum = " + ".join(f"(V{i} * V{i})" for i in range(1, 29))

    con = duckdb.connect(":memory:")
    sql = f"""
    COPY (
        WITH ranked AS (
            SELECT
                _tx_row_num::BIGINT AS tx_id,
                Time::DOUBLE AS time_sec,
                {v_cols},
                Amount::DOUBLE AS amount_eur,
                Class::TINYINT AS class_id,
                _ingested_at,
                _source_file,
                _batch_id,
                ROW_NUMBER() OVER (
                    PARTITION BY Time, {v_cols}, Amount, Class
                    ORDER BY _tx_row_num
                ) AS _dup_rank
            FROM read_parquet('{bronze_path.as_posix()}')
        )
        SELECT
            tx_id,
            time_sec,
            CASE WHEN time_sec < 86400.0 THEN 1 ELSE 2 END AS day_num,
            LEAST(47, GREATEST(0, FLOOR(time_sec / 3600.0)::INT)) AS hour_index,
            (LEAST(47, GREATEST(0, FLOOR(time_sec / 3600.0)::INT)) % 24) AS hour_of_day,
            CASE
                WHEN (LEAST(47, GREATEST(0, FLOOR(time_sec / 3600.0)::INT)) % 24) BETWEEN 0 AND 5
                    THEN 'Night (00-05)'
                WHEN (LEAST(47, GREATEST(0, FLOOR(time_sec / 3600.0)::INT)) % 24) BETWEEN 6 AND 11
                    THEN 'Morning (06-11)'
                WHEN (LEAST(47, GREATEST(0, FLOOR(time_sec / 3600.0)::INT)) % 24) BETWEEN 12 AND 17
                    THEN 'Afternoon (12-17)'
                ELSE 'Evening (18-23)'
            END AS time_window,
            (_dup_rank > 1) AS is_exact_duplicate,
            (amount_eur = 0.0) AS is_zero_amount,
            CASE
                WHEN amount_eur = 0.0 THEN 'ZERO'
                WHEN amount_eur <= 10.0 THEN 'MICRO'
                WHEN amount_eur <= 50.0 THEN 'SMALL'
                WHEN amount_eur <= 250.0 THEN 'MEDIUM'
                WHEN amount_eur <= 1000.0 THEN 'LARGE'
                ELSE 'HIGH_VALUE'
            END AS amount_tier_id,
            LN(1.0 + GREATEST(0.0, amount_eur)) AS log1p_amount,
            SQRT({v_sq_sum}) AS pca_l2_norm,
            (LEAST(47, GREATEST(0, FLOOR(time_sec / 3600.0)::INT)) = 47) AS is_partial_hour,
            CASE
                WHEN (_dup_rank > 1) AND class_id = 1 THEN 'EXACT_DUP_FRAUD'
                WHEN (_dup_rank > 1) AND class_id = 0 THEN 'EXACT_DUP_LEGIT'
                WHEN class_id = 1 THEN 'CONFIRMED_FRAUD'
                ELSE 'VALID_LEGIT'
            END AS row_category,
            amount_eur,
            class_id,
            {v_cols},
            _ingested_at,
            _source_file,
            _batch_id
        FROM ranked
    ) TO '{silver_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """
    con.execute(sql)
    con.close()
    return silver_path


def build_gold(silver_path: Path) -> Path:
    """Materialize Kimball Star Schema (dim_*, fact_transactions, SCD2 policy) & analytical marts."""
    db_path = GOLD_DIR / "credit_card_warehouse.duckdb"
    if db_path.exists():
        db_path.unlink()

    con = duckdb.connect(str(db_path))
    silver_sql = f"read_parquet('{silver_path.as_posix()}')"
    v_cols = ", ".join(f"s.V{i}" for i in range(1, 29))

    # 1. dim_time_bucket (with sk = -1 Unknown row)
    con.execute("""
    CREATE OR REPLACE TABLE dim_time_bucket AS
    SELECT
        -1 AS time_bucket_sk,
        -1 AS hour_index,
        -1 AS day_num,
        'Unknown' AS day_label,
        -1 AS hour_of_day,
        'Unknown' AS time_window,
        FALSE AS is_night_window,
        FALSE AS is_partial_hour
    UNION ALL
    SELECT
        h AS time_bucket_sk,
        h AS hour_index,
        CASE WHEN h < 24 THEN 1 ELSE 2 END AS day_num,
        CASE WHEN h < 24 THEN 'Day 1' ELSE 'Day 2' END AS day_label,
        (h % 24) AS hour_of_day,
        CASE
            WHEN (h % 24) BETWEEN 0 AND 5 THEN 'Night (00-05)'
            WHEN (h % 24) BETWEEN 6 AND 11 THEN 'Morning (06-11)'
            WHEN (h % 24) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
            ELSE 'Evening (18-23)'
        END AS time_window,
        ((h % 24) BETWEEN 0 AND 5) AS is_night_window,
        (h = 47) AS is_partial_hour
    FROM generate_series(0, 47) AS t(h);
    """)

    # 2. dim_amount_tier (with sk = -1 Unknown row)
    con.execute("""
    CREATE OR REPLACE TABLE dim_amount_tier AS
    SELECT * FROM (
        VALUES
            (-1, 'UNKNOWN', 'Unknown Tier', NULL::DOUBLE, NULL::DOUBLE, 0),
            (1, 'ZERO', 'Zero-Auth (€0.00)', 0.0, 0.0, 1),
            (2, 'MICRO', 'Micro (€0.01 - €10)', 0.01, 10.0, 2),
            (3, 'SMALL', 'Small (€10.01 - €50)', 10.01, 50.0, 3),
            (4, 'MEDIUM', 'Medium (€50.01 - €250)', 50.01, 250.0, 4),
            (5, 'LARGE', 'Large (€250.01 - €1,000)', 250.01, 1000.0, 5),
            (6, 'HIGH_VALUE', 'High-Value (> €1,000)', 1000.01, 1e9, 6)
    ) AS t(amount_tier_sk, amount_tier_id, tier_label, min_eur, max_eur, sort_order);
    """)

    # 3. dim_risk_class (with sk = -1 Unknown row)
    con.execute("""
    CREATE OR REPLACE TABLE dim_risk_class AS
    SELECT * FROM (
        VALUES
            (-1, -1, 'Unknown', 'Unclassified'),
            (0, 0, 'Legitimate', 'Normal Clearing'),
            (1, 1, 'Confirmed Fraud', 'Chargeback / Fraud Loss')
    ) AS t(class_sk, class_id, class_label, risk_severity);
    """)

    # 4. dim_rule_policy_scd2 (Demonstrating SCD Type 2 threshold governance)
    con.execute("""
    CREATE OR REPLACE TABLE dim_rule_policy_scd2 AS
    SELECT * FROM (
        VALUES
            (1, 'POL_FRAUD_GATE', 'Legacy High-Ticket Rule (Amount > €200)', 0.50, 200.0,
             DATE '2013-09-01', DATE '2013-09-02', FALSE),
            (2, 'POL_FRAUD_GATE', 'Cost-Optimized Multi-Signal Gate (ML + Zero-Auth Shield)',
             0.18, 0.0, DATE '2013-09-03', DATE '9999-12-31', TRUE)
    ) AS t(
        policy_sk, policy_id, policy_name, score_threshold, min_amount_eur,
        effective_from, effective_to, is_current
    );
    """)

    # 5. fact_transactions (1 row = 1 card transaction)
    con.execute(f"""
    CREATE OR REPLACE TABLE fact_transactions AS
    SELECT
        s.tx_id,
        COALESCE(dt.time_bucket_sk, -1) AS time_bucket_sk,
        COALESCE(da.amount_tier_sk, -1) AS amount_tier_sk,
        COALESCE(dc.class_sk, -1) AS class_sk,
        s.time_sec,
        s.amount_eur,
        s.log1p_amount,
        s.pca_l2_norm,
        s.class_id AS is_fraud,
        s.is_exact_duplicate,
        s.is_zero_amount,
        s.row_category,
        {v_cols}
    FROM {silver_sql} AS s
    LEFT JOIN dim_time_bucket AS dt ON s.hour_index = dt.hour_index
    LEFT JOIN dim_amount_tier AS da ON s.amount_tier_id = da.amount_tier_id
    LEFT JOIN dim_risk_class AS dc ON s.class_id = dc.class_id;
    """)

    # 6. Analytical Marts
    hourly_rows = pl.from_arrow(
        con.sql("""
            SELECT
                dt.hour_index,
                dt.day_num,
                dt.hour_of_day,
                dt.time_window,
                dt.is_partial_hour,
                COUNT(*) AS tx_count,
                SUM(f.is_fraud) AS fraud_count,
                SUM(f.amount_eur) AS gross_volume_eur,
                SUM(CASE WHEN f.is_fraud = 1 THEN f.amount_eur ELSE 0.0 END) AS fraud_volume_eur,
                COUNT(*) FILTER (WHERE NOT f.is_exact_duplicate) AS dedup_tx_count,
                SUM(f.is_fraud) FILTER (WHERE NOT f.is_exact_duplicate) AS dedup_fraud_count
            FROM fact_transactions AS f
            JOIN dim_time_bucket AS dt ON f.time_bucket_sk = dt.time_bucket_sk
            GROUP BY 1, 2, 3, 4, 5
            ORDER BY dt.hour_index
        """).to_arrow_table()
    )

    ci_records = []
    for row in hourly_rows.iter_rows(named=True):
        rate, ci_lo, ci_hi = wilson_ci(int(row["fraud_count"]), int(row["tx_count"]))
        ci_records.append(
            {
                **row,
                "fraud_rate": rate,
                "fraud_rate_bps": rate * 10000.0,
                "wilson_ci_low_bps": ci_lo * 10000.0,
                "wilson_ci_high_bps": ci_hi * 10000.0,
                "low_sample_flag": int(row["fraud_count"]) < 30,
            }
        )
    mart_hourly_df = pl.DataFrame(ci_records)
    con.register("_tmp_hourly", mart_hourly_df.to_arrow())
    con.execute("CREATE OR REPLACE TABLE mart_hourly_fraud_summary AS SELECT * FROM _tmp_hourly;")
    con.unregister("_tmp_hourly")

    tier_rows = pl.from_arrow(
        con.sql("""
            SELECT
                da.amount_tier_sk,
                da.amount_tier_id,
                da.tier_label,
                da.sort_order,
                COUNT(*) AS tx_count,
                SUM(f.is_fraud) AS fraud_count,
                SUM(f.amount_eur) AS gross_volume_eur,
                SUM(CASE WHEN f.is_fraud = 1 THEN f.amount_eur ELSE 0.0 END) AS fraud_volume_eur,
                COUNT(*) FILTER (WHERE NOT f.is_exact_duplicate) AS dedup_tx_count,
                SUM(f.is_fraud) FILTER (WHERE NOT f.is_exact_duplicate) AS dedup_fraud_count
            FROM fact_transactions AS f
            JOIN dim_amount_tier AS da ON f.amount_tier_sk = da.amount_tier_sk
            GROUP BY 1, 2, 3, 4
            ORDER BY da.sort_order
        """).to_arrow_table()
    )

    tier_ci = []
    for row in tier_rows.iter_rows(named=True):
        rate, ci_lo, ci_hi = wilson_ci(int(row["fraud_count"]), int(row["tx_count"]))
        tier_ci.append(
            {
                **row,
                "fraud_rate": rate,
                "fraud_rate_bps": rate * 10000.0,
                "wilson_ci_low_bps": ci_lo * 10000.0,
                "wilson_ci_high_bps": ci_hi * 10000.0,
                "low_sample_flag": int(row["fraud_count"]) < 30,
            }
        )
    mart_tier_df = pl.DataFrame(tier_ci)
    con.register("_tmp_tier", mart_tier_df.to_arrow())
    con.execute("CREATE OR REPLACE TABLE mart_amount_tier_summary AS SELECT * FROM _tmp_tier;")
    con.unregister("_tmp_tier")

    # Export Gold tables to ZSTD Parquet for BI / Streamlit / Python access
    gold_tables = [
        "dim_time_bucket",
        "dim_amount_tier",
        "dim_risk_class",
        "dim_rule_policy_scd2",
        "fact_transactions",
        "mart_hourly_fraud_summary",
        "mart_amount_tier_summary",
    ]
    for tbl in gold_tables:
        out_pq = GOLD_DIR / f"{tbl}.parquet"
        con.execute(f"COPY {tbl} TO '{out_pq.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD);")

    con.close()
    return db_path


def run_quality_gates(bronze_path: Path, silver_path: Path, db_path: Path) -> dict:
    """Assert uniqueness, zero orphan FKs, and 100% financial/count reconciliation."""
    con = duckdb.connect(str(db_path), read_only=True)

    # 1. Uniqueness checks
    dim_pk_checks = {}
    for tbl, pk in [
        ("dim_time_bucket", "time_bucket_sk"),
        ("dim_amount_tier", "amount_tier_sk"),
        ("dim_risk_class", "class_sk"),
        ("dim_rule_policy_scd2", "policy_sk"),
        ("fact_transactions", "tx_id"),
    ]:
        total, distinct_cnt = con.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT {pk}) FROM {tbl}"
        ).fetchone()
        assert total == distinct_cnt, f"PK uniqueness failed on {tbl}.{pk}: {total} != {distinct_cnt}"
        dim_pk_checks[tbl] = {"rows": int(total), "distinct_pk": int(distinct_cnt), "passed": True}

    # 2. Orphan FK checks
    orphan_time = con.execute("""
        SELECT COUNT(*) FROM fact_transactions f
        LEFT JOIN dim_time_bucket d ON f.time_bucket_sk = d.time_bucket_sk
        WHERE d.time_bucket_sk IS NULL
    """).fetchone()[0]
    orphan_tier = con.execute("""
        SELECT COUNT(*) FROM fact_transactions f
        LEFT JOIN dim_amount_tier d ON f.amount_tier_sk = d.amount_tier_sk
        WHERE d.amount_tier_sk IS NULL
    """).fetchone()[0]
    orphan_class = con.execute("""
        SELECT COUNT(*) FROM fact_transactions f
        LEFT JOIN dim_risk_class d ON f.class_sk = d.class_sk
        WHERE d.class_sk IS NULL
    """).fetchone()[0]
    assert orphan_time == 0 and orphan_tier == 0 and orphan_class == 0

    # 3. Cross-layer financial & count reconciliation
    b_cnt, b_amt, b_fraud, b_famt = con.execute(f"""
        SELECT COUNT(*), SUM(Amount), SUM(Class), SUM(CASE WHEN Class=1 THEN Amount ELSE 0 END)
        FROM read_parquet('{bronze_path.as_posix()}')
    """).fetchone()

    s_cnt, s_amt, s_fraud, s_famt, s_dups, s_dup_fraud, s_nulls = con.execute(f"""
        SELECT
            COUNT(*),
            SUM(amount_eur),
            SUM(class_id),
            SUM(CASE WHEN class_id=1 THEN amount_eur ELSE 0 END),
            SUM(CASE WHEN is_exact_duplicate THEN 1 ELSE 0 END),
            SUM(CASE WHEN is_exact_duplicate AND class_id=1 THEN 1 ELSE 0 END),
            SUM(CASE WHEN amount_eur IS NULL OR time_sec IS NULL THEN 1 ELSE 0 END)
        FROM read_parquet('{silver_path.as_posix()}')
    """).fetchone()

    g_cnt, g_amt, g_fraud, g_famt = con.execute("""
        SELECT
            COUNT(*),
            SUM(amount_eur),
            SUM(is_fraud),
            SUM(CASE WHEN is_fraud=1 THEN amount_eur ELSE 0 END)
        FROM fact_transactions
    """).fetchone()

    assert b_cnt == s_cnt == g_cnt
    assert b_fraud == s_fraud == g_fraud
    assert abs(b_amt - s_amt) < 1e-4 and abs(s_amt - g_amt) < 1e-4
    assert abs(b_famt - s_famt) < 1e-4 and abs(s_famt - g_famt) < 1e-4
    assert s_nulls == 0

    # Auto-generate Data Dictionary from DuckDB metadata
    tables_meta = {}
    for tbl in [
        "dim_time_bucket",
        "dim_amount_tier",
        "dim_risk_class",
        "dim_rule_policy_scd2",
        "fact_transactions",
        "mart_hourly_fraud_summary",
        "mart_amount_tier_summary",
    ]:
        cols = con.execute(f"DESCRIBE {tbl}").fetchall()
        tables_meta[tbl] = [{"column": c[0], "type": c[1]} for c in cols]

    con.close()

    audit = {
        "generated_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "author": "Bùi Nhất Phong (bnphongdata)",
        "reconciliation": {
            "bronze_rows": int(b_cnt),
            "silver_rows": int(s_cnt),
            "gold_fact_rows": int(g_cnt),
            "exact_duplicates_flagged": int(s_dups),
            "exact_duplicate_frauds_flagged": int(s_dup_fraud),
            "deduplicated_rows": int(s_cnt - s_dups),
            "deduplicated_frauds": int(s_fraud - s_dup_fraud),
            "gross_volume_eur": round(float(g_amt), 2),
            "fraud_count": int(g_fraud),
            "fraud_volume_eur": round(float(g_famt), 2),
            "null_count_critical": int(s_nulls),
        },
        "quality_gates": {
            "pk_uniqueness": dim_pk_checks,
            "orphan_foreign_keys": {
                "time_bucket_sk": int(orphan_time),
                "amount_tier_sk": int(orphan_tier),
                "class_sk": int(orphan_class),
            },
            "financial_reconciliation_diff_eur": round(abs(float(b_amt) - float(g_amt)), 6),
            "all_gates_passed": True,
        },
    }

    audit_path = OUTPUTS_DIR / "data_quality_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")

    _write_lineage_and_dictionary_docs(audit, tables_meta)
    return audit


def _write_lineage_and_dictionary_docs(audit: dict, tables_meta: dict) -> None:
    rec = audit["reconciliation"]
    lineage_md = f"""# Data Lineage & Cleaning Log

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Generated (UTC):** {audit["generated_at_utc"]}

---

## 1. End-to-End Reconciliation Summary

| Layer | Total Rows | Fraud Rows | Gross Volume (EUR) | Fraud Exposure (EUR) | Notes |
|---|---:|---:|---:|---:|---|
| **Raw CSV (`creditcard.csv`)** | {rec["bronze_rows"]:,} | {rec["fraud_count"]:,} | €{rec["gross_volume_eur"]:,.2f} | €{rec["fraud_volume_eur"]:,.2f} | 31 columns, 0 nulls |
| **Bronze Parquet** | {rec["bronze_rows"]:,} | {rec["fraud_count"]:,} | €{rec["gross_volume_eur"]:,.2f} | €{rec["fraud_volume_eur"]:,.2f} | Immutable + `_ingested_at`, `_batch_id` |
| **Silver Parquet** | {rec["silver_rows"]:,} | {rec["fraud_count"]:,} | €{rec["gross_volume_eur"]:,.2f} | €{rec["fraud_volume_eur"]:,.2f} | Flags `{rec["exact_duplicates_flagged"]:,}` exact dups (`{rec["exact_duplicate_frauds_flagged"]}` fraud) |
| **Gold `fact_transactions`** | {rec["gold_fact_rows"]:,} | {rec["fraud_count"]:,} | €{rec["gross_volume_eur"]:,.2f} | €{rec["fraud_volume_eur"]:,.2f} | Full ledger + `is_exact_duplicate` filter |
| **Gold Deduplicated Stream** | {rec["deduplicated_rows"]:,} | {rec["deduplicated_frauds"]:,} | — | — | Used for leakage-free ML & inference |

---

## 2. Cleaning & Engineering Rules Applied (Silver Layer)

1. **Deterministic Primary Key (`tx_id`):** Assigned 1-based row index `_tx_row_num` during Bronze ingestion to guarantee stable lineage back to raw file order.
2. **Exact Duplicate Flagging (`is_exact_duplicate`):**
   ```sql
   ROW_NUMBER() OVER (PARTITION BY Time, V1..V28, Amount, Class ORDER BY _tx_row_num) > 1
   ```
   *Rationale:* Preserves all `284,807` rows for `€25,162,590.01` financial reconciliation while isolating `1,081` exact duplicates (`19` fraud) so ML splits never suffer duplicate leakage.
3. **Zero-Amount Card-Testing Flag (`is_zero_amount`):** Identifies `Amount = €0.00` authorization pings (`1,825` transactions, `27` fraud = `1.48%` fraud rate vs `0.17%` portfolio average).
4. **Domain Amount Brackets (`amount_tier_id`):** Deterministic bucketing into `ZERO`, `MICRO`, `SMALL`, `MEDIUM`, `LARGE`, and `HIGH_VALUE`.
5. **Temporal & Diurnal Buckets:** Derived `day_num` (`1` vs `2`), `hour_index` (`0..47`), `hour_of_day` (`0..23`), `time_window`, and flagged `Hour 47` (`is_partial_hour = TRUE`, `3,592/3,600` seconds).
6. **Composite Anomaly Signal (`pca_l2_norm`):** Euclidean norm across orthogonal PCA components `SQRT(SUM(V_i^2))`.

---

## 3. Gold Kimball Star Schema (`erDiagram`)

```mermaid
erDiagram
    dim_time_bucket ||--o{{ fact_transactions : "time_bucket_sk"
    dim_amount_tier ||--o{{ fact_transactions : "amount_tier_sk"
    dim_risk_class ||--o{{ fact_transactions : "class_sk"
```
"""
    (DOCS_DIR / "data_lineage_and_cleaning.md").write_text(lineage_md, encoding="utf-8")

    # Data dictionary
    lines = [
        "# Gold Warehouse Data Dictionary",
        "",
        "**Author:** Bùi Nhất Phong (`bnphongdata`)  ",
        f"**Generated (UTC):** {audit['generated_at_utc']}",
        "",
        "---",
        "",
    ]
    scd_map = {
        "dim_time_bucket": "Type 1 (Static Calendar)",
        "dim_amount_tier": "Type 1 (Static Brackets)",
        "dim_risk_class": "Type 1 (Lookup)",
        "dim_rule_policy_scd2": "Type 2 (`effective_from`, `effective_to`, `is_current`)",
        "fact_transactions": "Immutable Transaction Fact (1 row = 1 transaction)",
        "mart_hourly_fraud_summary": "Gold Aggregate Mart (48 hourly buckets)",
        "mart_amount_tier_summary": "Gold Aggregate Mart (6 amount tiers)",
    }
    for tbl, cols in tables_meta.items():
        lines.append(f"## `{tbl}`")
        lines.append(f"- **SCD / Grain Policy:** {scd_map.get(tbl, 'Mart')}")
        lines.append("")
        lines.append("| Column | DuckDB Type |")
        lines.append("|---|---|")
        if tbl == "fact_transactions":
            # Summarize V1..V28 concisely while keeping all structural columns explicit
            non_v = [c for c in cols if not c["column"].startswith("V")]
            for c in non_v:
                lines.append(f"| `{c['column']}` | `{c['type']}` |")
            lines.append("| `V1` .. `V28` | `DOUBLE` (28 anonymized PCA components) |")
        else:
            for c in cols:
                lines.append(f"| `{c['column']}` | `{c['type']}` |")
        lines.append("")

    (DOCS_DIR / "data_dictionary.md").write_text("\n".join(lines), encoding="utf-8")


def run_warehouse_pipeline(raw_csv: Path = DEFAULT_RAW_CSV) -> dict:
    """Execute full Bronze -> Silver -> Gold pipeline and return Data Quality Audit."""
    bronze = build_bronze(raw_csv)
    silver = build_silver(bronze)
    db_path = build_gold(silver)
    return run_quality_gates(bronze, silver, db_path)


if __name__ == "__main__":
    result = run_warehouse_pipeline()
    print(json.dumps(result, indent=2))
