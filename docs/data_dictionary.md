# Gold Warehouse Data Dictionary

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Generated (UTC):** 2026-12-08T12:50:16+00:00

---

## `dim_time_bucket`
- **SCD / Grain Policy:** Type 1 (Static Calendar)

| Column | DuckDB Type |
|---|---|
| `time_bucket_sk` | `BIGINT` |
| `hour_index` | `BIGINT` |
| `day_num` | `INTEGER` |
| `day_label` | `VARCHAR` |
| `hour_of_day` | `BIGINT` |
| `time_window` | `VARCHAR` |
| `is_night_window` | `BOOLEAN` |
| `is_partial_hour` | `BOOLEAN` |

## `dim_amount_tier`
- **SCD / Grain Policy:** Type 1 (Static Brackets)

| Column | DuckDB Type |
|---|---|
| `amount_tier_sk` | `INTEGER` |
| `amount_tier_id` | `VARCHAR` |
| `tier_label` | `VARCHAR` |
| `min_eur` | `DOUBLE` |
| `max_eur` | `DOUBLE` |
| `sort_order` | `INTEGER` |

## `dim_risk_class`
- **SCD / Grain Policy:** Type 1 (Lookup)

| Column | DuckDB Type |
|---|---|
| `class_sk` | `INTEGER` |
| `class_id` | `INTEGER` |
| `class_label` | `VARCHAR` |
| `risk_severity` | `VARCHAR` |

## `dim_rule_policy_scd2`
- **SCD / Grain Policy:** Type 2 (`effective_from`, `effective_to`, `is_current`)

| Column | DuckDB Type |
|---|---|
| `policy_sk` | `INTEGER` |
| `policy_id` | `VARCHAR` |
| `policy_name` | `VARCHAR` |
| `score_threshold` | `DECIMAL(3,2)` |
| `min_amount_eur` | `DECIMAL(4,1)` |
| `effective_from` | `DATE` |
| `effective_to` | `DATE` |
| `is_current` | `BOOLEAN` |

## `fact_transactions`
- **SCD / Grain Policy:** Immutable Transaction Fact (1 row = 1 transaction)

| Column | DuckDB Type |
|---|---|
| `tx_id` | `BIGINT` |
| `time_bucket_sk` | `BIGINT` |
| `amount_tier_sk` | `INTEGER` |
| `class_sk` | `INTEGER` |
| `time_sec` | `DOUBLE` |
| `amount_eur` | `DOUBLE` |
| `log1p_amount` | `DOUBLE` |
| `pca_l2_norm` | `DOUBLE` |
| `is_fraud` | `TINYINT` |
| `is_exact_duplicate` | `BOOLEAN` |
| `is_zero_amount` | `BOOLEAN` |
| `row_category` | `VARCHAR` |
| `V1` .. `V28` | `DOUBLE` (28 anonymized PCA components) |

## `mart_hourly_fraud_summary`
- **SCD / Grain Policy:** Gold Aggregate Mart (48 hourly buckets)

| Column | DuckDB Type |
|---|---|
| `hour_index` | `BIGINT` |
| `day_num` | `BIGINT` |
| `hour_of_day` | `BIGINT` |
| `time_window` | `VARCHAR` |
| `is_partial_hour` | `BOOLEAN` |
| `tx_count` | `BIGINT` |
| `fraud_count` | `DECIMAL(38,0)` |
| `gross_volume_eur` | `DOUBLE` |
| `fraud_volume_eur` | `DOUBLE` |
| `dedup_tx_count` | `BIGINT` |
| `dedup_fraud_count` | `DECIMAL(38,0)` |
| `fraud_rate` | `DOUBLE` |
| `fraud_rate_bps` | `DOUBLE` |
| `wilson_ci_low_bps` | `DOUBLE` |
| `wilson_ci_high_bps` | `DOUBLE` |
| `low_sample_flag` | `BOOLEAN` |

## `mart_amount_tier_summary`
- **SCD / Grain Policy:** Gold Aggregate Mart (6 amount tiers)

| Column | DuckDB Type |
|---|---|
| `amount_tier_sk` | `BIGINT` |
| `amount_tier_id` | `VARCHAR` |
| `tier_label` | `VARCHAR` |
| `sort_order` | `BIGINT` |
| `tx_count` | `BIGINT` |
| `fraud_count` | `DECIMAL(38,0)` |
| `gross_volume_eur` | `DOUBLE` |
| `fraud_volume_eur` | `DOUBLE` |
| `dedup_tx_count` | `BIGINT` |
| `dedup_fraud_count` | `DECIMAL(38,0)` |
| `fraud_rate` | `DOUBLE` |
| `fraud_rate_bps` | `DOUBLE` |
| `wilson_ci_low_bps` | `DOUBLE` |
| `wilson_ci_high_bps` | `DOUBLE` |
| `low_sample_flag` | `BOOLEAN` |
