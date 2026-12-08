# Credit Card Fraud Risk Warehouse — Statistical Forensics & Cost-Sensitive ML (Polars + DuckDB)

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![DuckDB](https://img.shields.io/badge/Warehouse-DuckDB%202.0-FFF000?logo=duckdb&logoColor=black)](src/cc_fraud/warehouse.py)
[![Polars](https://img.shields.io/badge/ETL-Polars%20ZSTD-CD792C)](src/cc_fraud/warehouse.py)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit%20%2B%20Plotly-FF4B4B?logo=streamlit&logoColor=white)](app/dashboard.py)
[![Ruff](https://img.shields.io/badge/Lint-Ruff-D7FF64)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Author](https://img.shields.io/badge/Author-B%C3%B9i%20Nh%E1%BA%A5t%20Phong-1B365D)](https://github.com/bnphongdata)

> **TL;DR:** End-to-end **Medallion (`Bronze → Silver → Gold`) Kimball Star Schema** warehouse, **veteran-grade statistical forensics** (Wilson 95% CI, Mann-Whitney U + Cliff's Delta, Benjamini-Hochberg FDR, Kitagawa Mix-Shift), and **zero-leakage Out-of-Time fraud modeling** across **284,807 European cardholder transactions (€25.16M gross volume; 492 frauds; €60,127.97 exposure)**. Using **Polars, DuckDB, Scikit-Learn, Power BI DAX, Tableau, Streamlit, and Bilingual (EN & VI) CEO/CFO DOCX Reports**, optimal cost-weighted thresholding (`τ* = 0.95`) delivers **€13,831.93 Net Day-2 Savings (53.0% of Day-2 exposure)** at **81.3% Precision** and **73.6% Recall**. Built by **Bùi Nhất Phong** (`@bnphongdata`).

---

## Table of Contents

- [Executive Summary & Key Metrics](#executive-summary--key-metrics)
- [Architecture & Star Schema Data Model](#architecture--star-schema-data-model)
- [Data Quality & Lineage Reconciliation](#data-quality--lineage-reconciliation)
- [Key Analytical Findings](#key-analytical-findings)
- [Visual Analytics Gallery](#visual-analytics-gallery)
- [Deliverables & BI Semantic Layer](#deliverables--bi-semantic-layer)
- [Repository Structure](#repository-structure)
- [Quickstart & Reproduction](#quickstart--reproduction)
- [Dataset Citation, Author & License](#dataset-citation-author--license)

---

## Executive Summary & Key Metrics

| Executive KPI | Verified Value | Statistical / Financial Meaning |
|---|---:|---|
| **Total Transactions (Full Ledger)** | `284,807` | 48-hour continuous European card clearing stream (`0` to `172,792` sec) |
| **Deduplicated Event Stream** | `283,726` | Excludes `1,081` exact duplicate rows (`19` fraud) for leakage-free ML & testing |
| **Gross Transaction Volume** | `€25,162,590.01` | Legitimate ticket Median `€22.00` (IQR `€71.79`), Skewness `17.00`, Gini `0.754` |
| **Fraud Loss Exposure** | `€60,127.97` | `492` frauds full (`17.27 bps`), `473` deduplicated (`16.67 bps`); Gini `0.783` |
| **Zero-Auth (`€0.00`) Fraud Rate** | `138.3 bps` | **`8.70×` higher** than funded transactions (`Wilson 95% CI: 93.8–203.3 bps`, `p = 1.89e-35`) |
| **Night Window (`00–05`) Fraud Rate** | `48.2 bps` | **`3.50×` higher** than daytime (`13.8 bps`), peaking at Hour 2 (`133 bps`) & Hour 26 (`205 bps`) |
| **Out-of-Time ML Lift (Day 2 Holdout)** | `0.734 PR-AUC` | Supervised ML vs `0.093 PR-AUC` for unsupervised PCA L2 norm (`max VIF = 1.841`) |
| **Optimal CFO Net Savings (`τ* = 0.95`)** | `€13,831.93` | `182` alerts (`0.13%` vol), `81.3%` Precision, `73.6%` Recall (`€14,826.93` prevented − `€995` cost) |

---

## Architecture & Star Schema Data Model

### End-to-End Medallion & Delivery Flow

```mermaid
flowchart LR
    A["Raw CSV (150.8 MB)<br/>284,807 tx | 31 cols"] --> B["Bronze Parquet (ZSTD)<br/>Immutable + Audit Cols"]
    B --> C["Silver Parquet (DuckDB)<br/>Dup Flags, Tiers, PCA Norm"]
    C --> D["Gold Star Schema<br/>DuckDB + ZSTD Parquet"]
    D --> E["Statistical Forensics<br/>& Out-of-Time ML"]
    E --> F["BI & Executive Delivery<br/>DAX, Tableau, Streamlit, EN/VI DOCX"]
```

### Gold Kimball Star Schema (`erDiagram`)

```mermaid
erDiagram
    dim_time_bucket ||--o{ fact_transactions : "time_bucket_sk"
    dim_amount_tier ||--o{ fact_transactions : "amount_tier_sk"
    dim_risk_class ||--o{ fact_transactions : "class_sk"
```

| Layer / Component | Tooling Choice | Rationale |
|---|---|---|
| **Ingestion & Storage** | `Polars` + `ZSTD Parquet` | Fast typed CSV parsing and columnar compression (`150.8 MB` CSV → compact Parquet) |
| **Warehouse & SQL** | `DuckDB 2.0` | Zero-server analytical SQL engine for window deduplication, Star Schema joins, and quality gates |
| **Statistical Rigor** | `SciPy` + `Statsmodels` | Skew-safe non-parametric inference (Cliff's Delta, Wilson CI, BH-FDR, Kitagawa, ACF, VIF) |
| **Cost-Sensitive ML** | `Scikit-Learn` | Strict Day-1 → Day-2 temporal validation maximizing net EUR savings under ops/friction unit costs |
| **BI & Reporting** | `Power BI DAX`, `Tableau`, `Streamlit`, `python-docx` | Semantic-law compliant measures, interactive CFO threshold simulator, and bilingual DOCX briefs |

---

## Data Quality & Lineage Reconciliation

All automated Data Quality Gates pass (`0` orphan foreign keys, `100%` dimension primary key uniqueness, and `€0.00` cross-layer financial variance):

| Layer | Rows | Fraud Count | Gross Volume (EUR) | Fraud Exposure (EUR) | Governance Rule |
|---|---:|---:|---:|---:|---|
| **Raw CSV (`creditcard.csv`)** | `284,807` | `492` | `€25,162,590.01` | `€60,127.97` | `0` nulls, `0` malformed lines |
| **Bronze (`transactions_bronze.parquet`)** | `284,807` | `492` | `€25,162,590.01` | `€60,127.97` | Immutable + `_tx_row_num`, `_ingested_at`, `_batch_id` |
| **Silver (`transactions_silver.parquet`)** | `284,807` | `492` | `€25,162,590.01` | `€60,127.97` | Flags `1,081` exact duplicates (`19` fraud) & `1,825` Zero-Auth rows |
| **Gold (`fact_transactions`)** | `284,807` | `492` | `€25,162,590.01` | `€60,127.97` | Conformed `dim_*` keys with `-1` unknown fallback |
| **Gold Deduplicated View** | `283,726` | `473` | `€25,102,001.68` | `€58,591.39` | Leakage-free baseline for ML & statistical inference |

Full documentation: [docs/kpi_framework.md](docs/kpi_framework.md) | [docs/data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md) | [docs/data_dictionary.md](docs/data_dictionary.md) | [reports/outputs/data_quality_audit.json](reports/outputs/data_quality_audit.json).

---

## Key Analytical Findings

1. **Bimodal Fraud Ticket Profile & Skewness Trap:** Fraud transactions exhibit a *lower* Median (`€9.82`, IQR `€104.89`) than Legitimate transactions (`€22.00`, IQR `€71.79`; Bootstrap 95% CI diff: `-€15.59` to `-€2.55`), yet a **1.4× higher Mean (`€123.87` vs. `€88.41`)**. Fraudsters combine high-frequency micro/zero-amount card tests with large cash-outs: **the Top 20% of frauds drive `82.0%` of total fraud EUR (`Gini = 0.783`)**, and Large + High-Value tickets (`> €250`) account for **`74.0%` of deduplicated fraud EUR (`€43,365.34`)** while representing only `7.9%` of transactions.
2. **Zero-Auth (`€0.00`) Card-Testing Surge:** Zero-Auth pings carry a **`138.3 bps` fraud rate (`8.70×` relative risk** vs. funded transactions at `15.9 bps`, $\chi^2 = 154.4$, $p = 1.89 \times 10^{-35}$).
3. **Night Clearing Vulnerability (`00–05`):** Although night hours represent only `8.4%` of deduplicated transaction volume (`23,842` tx), they suffer **`48.2 bps` fraud (`3.50×` vs. daytime `13.8 bps`)**, with MAD Z-score spikes (`|M| > 3.5`) peaking at Hour 2 (`133 bps`) and Hour 26 (`205 bps`).
4. **Kitagawa Mix-Shift Rules Out Simpson's Paradox:** Fraud incidence fell `-4.45 bps` from Day 1 (`18.86 bps`) to Day 2 (`14.41 bps`). Kitagawa decomposition confirms **`-4.39 bps` (`98.7%`) is a Pure Rate Effect** and only `-0.06 bps` is ticket mix-shift.
5. **Why ROC-AUC Misleads & Cost-Weighted ML Wins:** An unsupervised PCA L2-norm anomaly detector reaches **`0.9586 ROC-AUC`** yet collapses to **`0.0929 PR-AUC`**. By contrast, Day-1-trained **Balanced Logistic Regression (`0.7342 PR-AUC`)** and **Cost-Weighted HistGradientBoosting (`0.7323 PR-AUC`, `90.6%` Precision at Top 0.1% alerts)** achieve decisive lift on Day 2. Optimizing `Net Savings = Prevented EUR − (€5.00 × Alerts) − (€2.50 × FP)` identifies **`τ* = 0.95`** as the CFO sweet spot (`€13,831.93` Net Day-2 Savings).

---

## Visual Analytics Gallery

| Temporal Risk & Wilson CI | Ticket-Tier Risk vs. Financial Exposure |
|---|---|
| ![Hourly card clearing volume vs fraud rate in basis points with Wilson 95 percent confidence intervals highlighting night hours 00 to 05 and MAD spike hours](reports/figures/fig1_hourly_volume_and_fraud_rate.png) | ![Horizontal bar comparison of fraud incidence rate in basis points with Wilson 95 percent CI versus share of gross EUR fraud loss across six ticket tiers](reports/figures/fig2_amount_tier_risk_and_exposure.png) |
| **Log-Scale Distribution & Lorenz Concentration** | **PCA Non-Parametric Effect Sizes (Cliff's Delta)** |
| ![Log-scale violin and boxplot comparing legitimate versus fraudulent transaction amounts paired with Lorenz curves showing Gini concentration of 0.783](reports/figures/fig3_ticket_distribution_and_lorenz.png) | ![Top ten PCA and anomaly signals ranked by Cliff's Delta non-parametric effect size with Benjamini-Hochberg FDR adjustment](reports/figures/fig4_pca_forensic_effect_sizes.png) |
| **Kitagawa Mix-Shift & Out-of-Time Model Benchmark** | **CFO Net Economic Savings Optimization Curve** |
| ![Kitagawa mix-shift waterfall decomposition from Day 1 to Day 2 paired with Day 2 out-of-time holdout PR-AUC and recall benchmark across three model paradigms](reports/figures/fig5_kitagawa_mix_shift_and_pr_curve.png) | ![CFO financial impact curves across decision thresholds showing optimal threshold 0.95 maximizing net economic savings at 13832 euros](reports/figures/fig6_cfo_net_savings_optimization.png) |

---

## Deliverables & BI Semantic Layer

- **Executive Report (English):** [reports/Credit_Card_Fraud_Executive_Report_EN.docx](reports/Credit_Card_Fraud_Executive_Report_EN.docx)
- **Executive Report (Vietnamese):** [reports/Credit_Card_Fraud_Bao_Cao_Dieu_Hanh_VI.docx](reports/Credit_Card_Fraud_Bao_Cao_Dieu_Hanh_VI.docx)
- **Power BI Project (`.pbip` + TMDL + 3-Page Vietnamese PBIR):** [bi/powerbi_project/CreditCardFraud.pbip](bi/powerbi_project/CreditCardFraud.pbip)
- **Power BI Semantic Measures (`DAX`):** [bi/powerbi_dax_measures.dax](bi/powerbi_dax_measures.dax)
- **Tableau Calculated Fields:** [bi/tableau_calculated_fields.md](bi/tableau_calculated_fields.md)
- **Interactive Streamlit + Plotly App:** [app/dashboard.py](app/dashboard.py)

<details>
<summary>Preview: Core Power BI DAX & Governance Laws</summary>

1. **Auto Date/Time OFF:** `fact_transactions[time_bucket_sk]` joins strictly to `dim_time_bucket[time_bucket_sk]`.
2. **Safe Division:** Every ratio uses `DIVIDE(Numerator, Denominator, 0)`.
3. **Single-Direction Star Schema:** `dim_* [1] -> [*] fact_transactions` (no Fact-to-Fact joins).
4. **Small-Sample Guardrail:** Segments with `fraud_count < 30` flag `Low Sample (n < 30) - Check Wilson CI`.

</details>

---

## Repository Structure

```text
Credit Card/
├── .github/workflows/ci.yml              # Ruff + Pytest CI pipeline
├── app/
│   └── dashboard.py                      # 3-tab Martini Glass Streamlit + Plotly CFO simulator
├── bi/
│   ├── powerbi_project/                  # Vietnamese 3-page .pbip + TMDL + PBIR + Theme + CSVs
│   ├── powerbi_dax_measures.dax          # Production DAX measures (4 semantic laws)
│   └── tableau_calculated_fields.md      # Tableau LOD & Wilson CI formulas
├── docs/
│   ├── kpi_framework.md                  # Driver tree & Single Source of Truth specs
│   ├── data_lineage_and_cleaning.md      # Medallion cleaning rules & Mermaid ER diagram
│   └── data_dictionary.md                # Auto-generated Gold table dictionary
├── reports/
│   ├── Credit_Card_Fraud_Executive_Report_EN.docx
│   ├── Credit_Card_Fraud_Bao_Cao_Dieu_Hanh_VI.docx
│   ├── figures/                          # 6 publication-grade 200-DPI PNG charts
│   └── outputs/                          # JSON audits, CFO threshold curve & scored holdout
├── src/cc_fraud/
│   ├── __init__.py
│   ├── stats_helpers.py                  # Cliff's Delta, Wilson CI, BH-FDR, Gini, Kitagawa
│   ├── warehouse.py                      # Polars + DuckDB Medallion & Star Schema ETL
│   ├── analytics.py                      # Statistical forensics & Day-2 out-of-time ML
│   ├── charts.py                         # Okabe-Ito 200-DPI visual generator
│   ├── docx_reports.py                   # Bilingual EN/VI DOCX report builder
│   └── run_all.py                        # End-to-end orchestrator
├── tests/
│   └── test_pipeline.py                  # Unit, reconciliation & deliverable QA tests
├── LICENSE                               # MIT License (Bùi Nhất Phong)
└── pyproject.toml                        # uv / Ruff / Pytest project config
```

---

## Quickstart & Reproduction

> **Raw Data Note:** `creditcard.csv` (150.8 MB) and local Parquet/DuckDB binaries exceed GitHub's 100 MB file limit and are excluded via `.gitignore`. Download the [ULB Credit Card Fraud Detection Dataset](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) and place it at `creditcard.csv/creditcard.csv` before running the full pipeline.

```powershell
# 1. Install dependencies with uv (Python 3.12)
uv sync --python 3.12

# 2. Run the full Medallion -> Forensics -> Charts -> Bilingual DOCX pipeline
$env:PYTHONPATH="src"; uv run python -m cc_fraud.run_all

# 3. Launch the interactive CFO Fraud Risk Dashboard
uv run streamlit run app/dashboard.py

# 4. Run automated code quality & warehouse QA tests
uv run ruff check src tests app
uv run pytest -v
```

---

## Dataset Citation, Author & License

- **Dataset Citation:** Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson, and Gianluca Bontempi. *Calibrating Probability with Undersampling for Unbalanced Classification.* IEEE Symposium Series on Computational Intelligence (SSCI), 2015 (ULB Machine Learning Group).
- **Author:** **Bùi Nhất Phong** ([@bnphongdata](https://github.com/bnphongdata))
- **License:** Released under the [MIT License](LICENSE).
