# Data Lineage & Cleaning Log

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Generated (UTC):** 2026-12-08T12:50:16+00:00

---

## 1. End-to-End Reconciliation Summary

| Layer | Total Rows | Fraud Rows | Gross Volume (EUR) | Fraud Exposure (EUR) | Notes |
|---|---:|---:|---:|---:|---|
| **Raw CSV (`creditcard.csv`)** | 284,807 | 492 | €25,162,590.01 | €60,127.97 | 31 columns, 0 nulls |
| **Bronze Parquet** | 284,807 | 492 | €25,162,590.01 | €60,127.97 | Immutable + `_ingested_at`, `_batch_id` |
| **Silver Parquet** | 284,807 | 492 | €25,162,590.01 | €60,127.97 | Flags `1,081` exact dups (`19` fraud) |
| **Gold `fact_transactions`** | 284,807 | 492 | €25,162,590.01 | €60,127.97 | Full ledger + `is_exact_duplicate` filter |
| **Gold Deduplicated Stream** | 283,726 | 473 | — | — | Used for leakage-free ML & inference |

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
    dim_time_bucket ||--o{ fact_transactions : "time_bucket_sk"
    dim_amount_tier ||--o{ fact_transactions : "amount_tier_sk"
    dim_risk_class ||--o{ fact_transactions : "class_sk"
```
