# KPI Framework & Single Source of Truth (SSOT)

**Project:** Credit Card Fraud Risk Warehouse & Cost-Sensitive Detection  
**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Reporting Currency:** Euro (`EUR`, `€`)  
**Dataset Scope:** ULB European Cardholders — 48-hour continuous clearing window (`Time` = `0` to `172,792` seconds; 284,807 total transactions).

---

## 1. Executive Decision & Driver / KPI Tree

**Executive Decision:** Determine the optimal automated fraud-scoring threshold and tiered risk-intervention rules (Zero-Amount Card-Testing Shield + Night-Window Step-Up + High-Value Scoring) to minimize **Total Cost of Fraud** without causing unnecessary false declines for genuine cardholders.

```text
Total Fraud Risk Cost (EUR)
├── Direct Fraud Loss Exposure (EUR)
│   = Total Transactions × Fraud Rate (%) × Mean Fraud Ticket (EUR)
├── Operational Investigation Cost (EUR)
│   = Flagged Alerts × Unit Manual Review Cost (€5.00 / alert)
└── Legitimate Cardholder Friction Cost (EUR)
    = False Positives × Friction Penalty (€2.50 / false decline or step-up)
```

---

## 2. Single Source of Truth Metric Definitions

| Metric Name | Formula / Numerator & Denominator | Grain | Exclusions / Guardrails | Owner |
|---|---|---|---|---|
| **Total Transactions** | `COUNT(tx_id)` | Transaction | Full stream = 284,807; Deduplicated sensitivity stream = 283,726 | Risk Data Eng |
| **Gross Transaction Volume (EUR)** | `SUM(amount_eur)` | Transaction | Zero-amount (`€0.00`) auth pings included in count; contribute `€0.00` to volume | Finance / Treasury |
| **Fraud Transaction Count** | `SUM(CASE WHEN is_fraud THEN 1 ELSE 0 END)` | Transaction | Ground truth `Class = 1` (492 full; 473 deduplicated) | Fraud Ops |
| **Fraud Rate (bps & %)** | `Fraud Count / Total Transactions` (`× 10,000` for bps) | Portfolio / Segment | Always report **Wilson 95% CI**; flag segments with `fraud_count < 30` as low-support | Fraud Analytics |
| **Fraud Loss Exposure (EUR)** | `SUM(CASE WHEN is_fraud THEN amount_eur ELSE 0 END)` | Transaction | Gross face value of confirmed fraud transactions (`€60,127.97` full) | CFO / Risk |
| **Fraud Value Share (bps)** | `Fraud Loss Exposure / Gross Transaction Volume × 10,000` | Portfolio / Segment | Measures financial severity rather than count incidence | CFO / Risk |
| **PR-AUC (Average Precision)** | Area under Precision-Recall curve on **Day 2 Out-of-Time Holdout** | Model Eval | Computed on deduplicated Day 2 stream to prevent duplicate leakage | Risk ML |
| **Net Risk Savings (EUR)** | `Detected Fraud EUR - (FP × €7.50) - (TP × €5.00)` | Policy / Threshold | Assumes €5.00 ops review per alert + €2.50 customer friction per FP; baseline = no model | Risk Strategy |

---

## 3. Data Privacy, Duplicate & Boundary Policies

1. **Anonymization / PII Guardrail:** Features `V1–V28` are already PCA-transformed orthogonal components; zero PII columns (cardholder name, PAN, CVV, address, email) exist in source data.
2. **Exact Duplicates (`1,081` rows, including `19` fraud):** Preserved in Bronze (`_ingested_at`, `_batch_id`), explicitly flagged in Silver (`is_exact_duplicate = TRUE`), and tracked in Gold so BI reports both **Full Ledger** (financial reconciliation) and **Deduplicated Event Stream** (leakage-free ML & hypothesis testing).
3. **Time Boundary (`48.00` hours):** `Hour 0–23` = Day 1 (`[0, 86400)` sec); `Hour 24–47` = Day 2 (`[86400, 172792]` sec). `Hour 47` spans `3,592 / 3,600` seconds (`99.8%` complete).
