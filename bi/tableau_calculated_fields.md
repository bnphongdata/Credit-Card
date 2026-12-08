# Tableau Calculated Fields — Credit Card Fraud Risk Warehouse

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Data Source:** Gold Star Schema (`fact_transactions` joined to `dim_time_bucket`, `dim_amount_tier`, `dim_risk_class`)

---

## 1. Core Volume & Fraud Metrics

```text
// 1. Gross Transaction Volume (EUR)
SUM([amount_eur])

// 2. Deduplicated Transaction Count (Leakage-Free Stream)
SUM(IF NOT [is_exact_duplicate] THEN 1 ELSE 0 END)

// 3. Fraud Loss Exposure (EUR)
SUM(IF [is_fraud] = 1 THEN [amount_eur] ELSE 0 END)

// 4. Fraud Rate (bps) - Safe Division
(SUM(IF [is_fraud] = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT([tx_id]), 0)) * 10000

// 5. Fraud Rate Deduplicated (bps)
(SUM(IF [is_fraud] = 1 AND NOT [is_exact_duplicate] THEN 1 ELSE 0 END)
 / NULLIF(SUM(IF NOT [is_exact_duplicate] THEN 1 ELSE 0 END), 0)) * 10000

// 6. Fraud Value Share (bps)
([Fraud Loss Exposure (EUR)] / NULLIF([Gross Transaction Volume (EUR)], 0)) * 10000
```

---

## 2. Wilson 95% Confidence Interval Bounds (in bps)

```text
// 7. Wilson Center p_hat
SUM(IF [is_fraud] = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT([tx_id]), 0)

// 8. Wilson 95% CI Lower Bound (bps)
MAX(0, (
    (([Wilson Center p_hat] + (1.96^2) / (2 * COUNT([tx_id])))
     - 1.96 * SQRT(([Wilson Center p_hat] * (1 - [Wilson Center p_hat]) + (1.96^2) / (4 * COUNT([tx_id]))) / COUNT([tx_id])))
    / (1 + (1.96^2) / COUNT([tx_id]))
)) * 10000

// 9. Wilson 95% CI Upper Bound (bps)
MIN(1, (
    (([Wilson Center p_hat] + (1.96^2) / (2 * COUNT([tx_id])))
     + 1.96 * SQRT(([Wilson Center p_hat] * (1 - [Wilson Center p_hat]) + (1.96^2) / (4 * COUNT([tx_id]))) / COUNT([tx_id])))
    / (1 + (1.96^2) / COUNT([tx_id]))
)) * 10000
```

---

## 3. Operational Risk Tiers & Guardrails

```text
// 10. Zero-Amount Card-Testing Flag
IF [amount_eur] = 0 THEN "Zero-Auth (€0.00)" ELSE "Funded Transaction (> €0)" END

// 11. Small Sample Reliability Flag (n < 30 fraud guardrail)
IF SUM(IF [is_fraud] = 1 THEN 1 ELSE 0 END) < 30
THEN "Low Support (n < 30)"
ELSE "Reliable (n >= 30)"
END

// 12. Tier Share of Fraud Exposure (LOD)
SUM(IF [is_fraud] = 1 THEN [amount_eur] ELSE 0 END)
/ ATTR({ FIXED : SUM(IF [is_fraud] = 1 THEN [amount_eur] ELSE 0 END) })
```
