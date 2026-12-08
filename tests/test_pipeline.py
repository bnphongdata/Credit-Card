"""Automated QA test suite for statistical rigor, warehouse gates & deliverables.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np
import pytest

from cc_fraud.pbi_report_builder import validate_pbir_and_tmdl
from cc_fraud.stats_helpers import (
    benjamini_hochberg_fdr,
    cliffs_delta,
    gini_coefficient,
    kitagawa_mix_shift,
    mad_modified_zscore,
    robust_summary,
    wilson_ci,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_DB = PROJECT_ROOT / "data" / "gold" / "credit_card_warehouse.duckdb"
AUDIT_JSON = PROJECT_ROOT / "reports" / "outputs" / "data_quality_audit.json"
SUMMARY_JSON = PROJECT_ROOT / "reports" / "outputs" / "analytics_summary.json"


def test_robust_summary_and_gini() -> None:
    arr = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
    s = robust_summary(arr)
    assert s["median"] == 3.0
    assert s["mean"] > s["median"]
    assert s["winsorized_mean_5pct"] == pytest.approx(s["mean"])
    assert 0.5 < gini_coefficient(arr) < 1.0


def test_mad_and_cliffs_delta() -> None:
    arr = np.array([10.0, 11.0, 10.5, 10.2, 9.8, 500.0])
    _, mask = mad_modified_zscore(arr, threshold=3.5)
    assert bool(mask[-1]) is True
    assert bool(mask[0]) is False
    delta = cliffs_delta([100, 110, 120], [1, 2, 3])
    assert delta == pytest.approx(1.0)


def test_wilson_fdr_and_kitagawa() -> None:
    rate, lo, hi = wilson_ci(25, 1808)
    assert lo < rate < hi
    q_vals, rej = benjamini_hochberg_fdr([0.001, 0.04, 0.50], alpha=0.05)
    assert list(rej) == [True, False, False]
    assert q_vals[0] < 0.05

    k = kitagawa_mix_shift([0.5, 0.5], [0.02, 0.04], [0.5, 0.5], [0.01, 0.03])
    assert k["total_change"] == pytest.approx(-0.01)
    assert k["pure_rate_effect"] == pytest.approx(-0.01)
    assert k["mix_shift_effect"] == pytest.approx(0.0)


def test_checked_in_outputs_and_reconciliation() -> None:
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))

    rec = audit["reconciliation"]
    assert rec["bronze_rows"] == 284807
    assert rec["deduplicated_rows"] == 283726
    assert rec["fraud_count"] == 492
    assert rec["deduplicated_frauds"] == 473
    assert rec["gross_volume_eur"] == pytest.approx(25162590.01, abs=1e-2)
    assert rec["fraud_volume_eur"] == pytest.approx(60127.97, abs=1e-2)
    assert audit["quality_gates"]["all_gates_passed"] is True

    opt = summary["temporal_modeling_day2_holdout"]["optimal_threshold_hgb"]
    assert opt["net_savings_eur"] > 13000.0
    assert opt["precision"] > 0.75


def test_deliverable_files_present() -> None:
    expected = [
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "LICENSE",
        PROJECT_ROOT / "docs" / "kpi_framework.md",
        PROJECT_ROOT / "docs" / "data_lineage_and_cleaning.md",
        PROJECT_ROOT / "docs" / "data_dictionary.md",
        PROJECT_ROOT / "bi" / "powerbi_dax_measures.dax",
        PROJECT_ROOT / "bi" / "tableau_calculated_fields.md",
        PROJECT_ROOT / "bi" / "powerbi_project" / "CreditCardFraud.pbip",
        PROJECT_ROOT / "app" / "dashboard.py",
        PROJECT_ROOT / "reports" / "Credit_Card_Fraud_Executive_Report_EN.docx",
        PROJECT_ROOT / "reports" / "Credit_Card_Fraud_Bao_Cao_Dieu_Hanh_VI.docx",
    ]
    for path in expected:
        assert path.exists(), f"Missing deliverable: {path}"

    figs = list((PROJECT_ROOT / "reports" / "figures").glob("fig*.png"))
    assert len(figs) == 6
    for f in figs:
        assert f.stat().st_size > 10_000


@pytest.mark.skipif(not GOLD_DB.exists(), reason="Local DuckDB Gold warehouse is gitignored in CI")
def test_gold_duckdb_integrity() -> None:
    con = duckdb.connect(str(GOLD_DB), read_only=True)
    cnt, amt, fr = con.execute(
        "SELECT COUNT(*), SUM(amount_eur), SUM(is_fraud) FROM fact_transactions"
    ).fetchone()
    orphans = con.execute("""
        SELECT COUNT(*) FROM fact_transactions f
        LEFT JOIN dim_time_bucket dt ON f.time_bucket_sk = dt.time_bucket_sk
        LEFT JOIN dim_amount_tier da ON f.amount_tier_sk = da.amount_tier_sk
        LEFT JOIN dim_risk_class dc ON f.class_sk = dc.class_sk
        WHERE dt.time_bucket_sk IS NULL OR da.amount_tier_sk IS NULL OR dc.class_sk IS NULL
    """).fetchone()[0]
    con.close()
    assert cnt == 284807
    assert fr == 492
    assert amt == pytest.approx(25162590.01, abs=1e-2)
    assert orphans == 0


def test_pbi_pbir_and_tmdl_bindings() -> None:
    res = validate_pbir_and_tmdl()
    assert res["validation_passed"] is True
    assert res["schema_errors"] == 0
    assert res["missing_bindings"] == 0
    assert res["checked_visuals"] == 30

