"""End-to-end orchestrator: Bronze -> Silver -> Gold -> Forensics -> Charts -> DOCX.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

from cc_fraud.analytics import run_statistical_forensics
from cc_fraud.charts import build_all_charts
from cc_fraud.docx_reports import build_all_docx_reports
from cc_fraud.warehouse import run_warehouse_pipeline


def main() -> None:
    print("[1/4] Running Medallion Warehouse & Quality Gates...")
    audit = run_warehouse_pipeline()
    print(f"      Passed Quality Gates: {audit['quality_gates']['all_gates_passed']}")

    print("[2/4] Running Statistical Forensics & Day-2 Out-of-Time ML...")
    summary = run_statistical_forensics()
    opt = summary["temporal_modeling_day2_holdout"]["optimal_threshold_hgb"]
    print(f"      Optimal τ*={opt['threshold']:.2f} | Net Savings=€{opt['net_savings_eur']:,.2f}")

    print("[3/4] Rendering 200-DPI Publication Charts...")
    charts = build_all_charts()
    print(f"      Saved {len(charts)} figures to reports/figures/")

    print("[4/4] Generating Bilingual Executive DOCX Reports (EN & VI)...")
    docs = build_all_docx_reports()
    print(f"      Saved {len(docs)} DOCX reports to reports/")


if __name__ == "__main__":
    main()
