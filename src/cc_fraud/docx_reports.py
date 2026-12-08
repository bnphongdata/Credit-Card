"""Bilingual (EN & VI) CEO/CFO Executive DOCX Report Generator.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUTS_DIR = PROJECT_ROOT / "reports" / "outputs"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
REPORTS_DIR = PROJECT_ROOT / "reports"

NAVY_HEX = "1B365D"
SLATE_HEX = "64748B"
SOFT_BG_HEX = "F1F5F9"
NAVY_RGB = RGBColor(0x1B, 0x36, 0x5D)
SLATE_RGB = RGBColor(0x64, 0x74, 0x8B)
DARK_RGB = RGBColor(0x1E, 0x29, 0x3B)


def _set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    hdr_cells = tbl.rows[0].cells
    for idx, h in enumerate(headers):
        _set_cell_bg(hdr_cells[idx], NAVY_HEX)
        _set_cell_margins(hdr_cells[idx])
        p = hdr_cells[idx].paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row in enumerate(rows):
        cells = tbl.rows[r_idx + 1].cells
        bg = SOFT_BG_HEX if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            _set_cell_bg(cells[c_idx], bg)
            _set_cell_margins(cells[c_idx])
            p = cells[c_idx].paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(9.0)
            run.font.color.rgb = DARK_RGB
    doc.add_paragraph()


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY_RGB
        run.font.name = "Calibri"


def _add_callout(doc: Document, title: str, body: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    cell = tbl.rows[0].cells[0]
    _set_cell_bg(cell, SOFT_BG_HEX)
    _set_cell_margins(cell, top=120, bottom=120, left=160, right=160)
    p = cell.paragraphs[0]
    r1 = p.add_run(title + "\n")
    r1.bold = True
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = NAVY_RGB
    r2 = p.add_run(body)
    r2.font.size = Pt(9.8)
    r2.font.color.rgb = DARK_RGB
    doc.add_paragraph()


def _add_figure(doc: Document, filename: str, caption: str) -> None:
    fig_path = FIGURES_DIR / filename
    if fig_path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(fig_path), width=Inches(6.3))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        r.italic = True
        r.font.size = Pt(8.8)
        r.font.color.rgb = SLATE_RGB


def _save_safe(doc: Document, target: Path) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(str(target))
        return target
    except PermissionError:
        alt = target.with_name(f"{target.stem}_v2{target.suffix}")
        doc.save(str(alt))
        return alt


def _init_doc(title: str, subtitle: str, header_text: str) -> Document:
    doc = Document()
    doc.core_properties.author = "Bùi Nhất Phong (bnphongdata)"
    doc.core_properties.title = title

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.font.color.rgb = DARK_RGB

    sec = doc.sections[0]
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.8)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)

    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hdr.add_run(header_text)
    hr.font.size = Pt(8.5)
    hr.font.color.rgb = SLATE_RGB

    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = ftr.add_run("Author: Bùi Nhất Phong (bnphongdata) | Medallion Warehouse & Risk Analytics")
    fr.font.size = Pt(8.5)
    fr.font.color.rgb = SLATE_RGB

    # Cover banner
    p_title = doc.add_paragraph()
    p_title.space_before = Pt(36)
    rt = p_title.add_run(title)
    rt.bold = True
    rt.font.size = Pt(22)
    rt.font.color.rgb = NAVY_RGB

    p_sub = doc.add_paragraph()
    rs = p_sub.add_run(subtitle)
    rs.font.size = Pt(12.5)
    rs.font.color.rgb = SLATE_RGB

    p_meta = doc.add_paragraph()
    rm = p_meta.add_run("Prepared by: Bùi Nhất Phong (bnphongdata)  |  Stack: Polars, DuckDB, Star Schema, Cost-Weighted ML")
    rm.font.size = Pt(9.5)
    rm.font.color.rgb = SLATE_RGB
    doc.add_page_break()
    return doc


def build_english_report(summary: dict, audit: dict) -> Path:
    rec = audit["reconciliation"]
    dist = summary["distribution_forensics"]
    prop = summary["proportion_forensics"]
    kit = summary["kitagawa_mix_shift_day1_to_day2"]["by_amount_tier"]
    mod = summary["temporal_modeling_day2_holdout"]
    opt = mod["optimal_threshold_hgb"]
    exp = mod["experiment_sizing_14d_15pct_holdout"]
    boot_m = summary["hypothesis_testing"]["bootstrap_median_amount_diff"]

    doc = _init_doc(
        "Credit Card Fraud Risk & Cost-Optimization Report",
        "Executive Decision Brief: Statistical Forensics, Star Schema Reconciliation & Net Savings Policy",
        "Credit Card Fraud Risk Intelligence (EN) | Bùi Nhất Phong",
    )

    _add_heading(doc, "1. Executive Summary (BLUF)")
    _add_callout(
        doc,
        "Bottom Line Up Front — Deploy Cost-Weighted Scoring at τ* = 0.95 + Zero-Auth Shield",
        (
            f"Across {rec['bronze_rows']:,} transactions (€{rec['gross_volume_eur']:,.2f} gross volume), "
            f"{rec['fraud_count']} confirmed frauds generated €{rec['fraud_volume_eur']:,.2f} in direct loss exposure "
            f"(17.27 bps incidence; 23.90 bps value share). Using strict Day-1 Train -> Day-2 Out-of-Time validation "
            f"on deduplicated events, our HistGradientBoosting model at threshold τ* = {opt['threshold']:.2f} flags only "
            f"{opt['alerts']} alerts (0.13% of volume), achieves {opt['precision']*100:.1f}% precision and {opt['recall']*100:.1f}% recall, "
            f"and delivers €{opt['net_savings_eur']:,.2f} in Net Day-2 Savings ({opt['net_savings_eur']/mod['test_fraud_exposure_eur']*100:.1f}% of exposure) "
            f"after €{opt['ops_cost_eur']:,.0f} review and €{opt['friction_cost_eur']:,.0f} customer friction costs."
        ),
    )

    _add_styled_table(
        doc,
        ["Executive KPI", "Verified Value", "Statistical / Financial Context"],
        [
            ["Total Clearing Ledger (48h)", f"{rec['bronze_rows']:,} tx", f"Deduplicated unique events: {rec['deduplicated_rows']:,} (1,081 exact dups flagged)"],
            ["Gross Transaction Volume", f"€{rec['gross_volume_eur']:,.2f}", f"Legit Median €{dist['legit_dedup']['median']:.2f} (IQR €{dist['legit_dedup']['iqr']:.2f})"],
            ["Fraud Loss Exposure", f"€{rec['fraud_volume_eur']:,.2f}", f"{rec['fraud_count']} frauds full | {rec['deduplicated_frauds']} unique | Gini = {dist['fraud_dedup']['gini']:.3f}"],
            ["Zero-Auth (€0.00) Fraud Rate", f"{prop['zero_amount_vs_nonzero']['zero_rate_bps']:.1f} bps", f"{prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× higher than funded tx (Wilson CI: 93.8–203.3 bps)"],
            ["Night Window (00–05) Rate", f"{prop['night_vs_daytime']['night_rate_bps']:.1f} bps", f"{prop['night_vs_daytime']['relative_risk']:.1f}× higher than daytime 06–23 (p = 2.64e-35)"],
            ["Day-2 Out-of-Time Net Savings", f"€{opt['net_savings_eur']:,.2f}", f"At τ*={opt['threshold']:.2f}: €{opt['prevented_eur']:,.2f} prevented, {opt['tp']} TP / {opt['fp']} FP"],
        ],
    )

    _add_heading(doc, "2. Quantified Risk Drivers & Distribution Forensics")
    doc.add_paragraph(
        f"1. Bimodal Fraud Ticket Profile & Skewness Trap: Fraud transactions show a lower Median (€{dist['fraud_dedup']['median']:.2f}) "
        f"than Legitimate transactions (€{dist['legit_dedup']['median']:.2f}; Bootstrap 95% CI diff: €{boot_m['ci_low']:.2f} to €{boot_m['ci_high']:.2f}), "
        f"yet a 1.4× higher Mean (€{dist['fraud_dedup']['mean']:.2f} vs €{dist['legit_dedup']['mean']:.2f}). Why? Fraudsters pair Zero-Auth (€0.00) card-testing "
        f"probes with high-ticket cash-outs: the Top 20% of fraud events account for {dist['fraud_dedup']['top_20pct_share']*100:.1f}% of all fraud EUR lost."
    )
    doc.add_paragraph(
        f"2. Zero-Auth (€0.00) & Exact Replay Risk: Zero-Auth authorizations suffer {prop['zero_amount_vs_nonzero']['zero_rate_bps']:.1f} bps fraud "
        f"({prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× non-zero, Chi2={prop['zero_amount_vs_nonzero']['chi2']:.1f}). "
        f"Exact duplicate replays (1,081 rows) exhibit {prop['duplicates_vs_unique']['dup_rate_bps']:.1f} bps ({prop['duplicates_vs_unique']['relative_risk']:.1f}× unique)."
    )
    doc.add_paragraph(
        f"3. Kitagawa Mix-Shift Verification (Day 1 -> Day 2): Aggregate fraud rate declined by {kit['total_change_bps']:+.2f} bps "
        f"(from {kit['agg_period_0_bps']:.2f} to {kit['agg_period_1_bps']:.2f} bps). Kitagawa decomposition proves {kit['pure_rate_effect_bps']:+.2f} bps "
        f"is Pure Rate Effect and only {kit['mix_shift_effect_bps']:+.2f} bps is Ticket Mix-Shift — ruling out Simpson's Paradox."
    )

    _add_figure(doc, "fig1_hourly_volume_and_fraud_rate.png", "Figure 1: Hourly transaction clearing volume vs. fraud rate (bps) with Wilson 95% CI.")
    _add_figure(doc, "fig2_amount_tier_risk_and_exposure.png", "Figure 2: Fraud incidence rate (bps) vs. EUR loss share across ticket tiers.")
    _add_figure(doc, "fig3_ticket_distribution_and_lorenz.png", "Figure 3: Log-scale ticket distributions and Lorenz EUR concentration curves.")
    _add_figure(doc, "fig4_pca_forensic_effect_sizes.png", "Figure 4: Top 10 PCA signals ranked by Cliff's Delta effect size (BH-FDR q < 0.001).")

    _add_heading(doc, "3. Zero-Leakage Modeling & CFO Economics")
    doc.add_paragraph(
        "To eliminate future leakage and duplicate-row memorization, all models were trained strictly on Day-1 deduplicated events "
        f"(n = {mod['train_rows_day1_dedup']:,}, 272 frauds) and evaluated on Day-2 deduplicated holdout (n = {mod['test_rows_day2_dedup']:,}, "
        f"201 frauds, €{mod['test_fraud_exposure_eur']:,.2f} exposure). Max VIF across all 31 predictors is {mod['max_vif']} (< 5.0)."
    )
    _add_styled_table(
        doc,
        ["Model Paradigm", "PR-AUC", "ROC-AUC", "Recall @ 0.1% Alerts", "Recall @ 0.5% Alerts"],
        [
            [
                m["model"],
                f"{m['pr_auc']:.4f}",
                f"{m['roc_auc']:.4f}",
                f"{m['alert_budgets']['top_0.1pct']['recall']*100:.1f}% (Prec {m['alert_budgets']['top_0.1pct']['precision']*100:.1f}%)",
                f"{m['alert_budgets']['top_0.5pct']['recall']*100:.1f}% (Prec {m['alert_budgets']['top_0.5pct']['precision']*100:.1f}%)",
            ]
            for m in mod["models"]
        ],
    )
    _add_figure(doc, "fig5_kitagawa_mix_shift_and_pr_curve.png", "Figure 5: Kitagawa Mix-Shift waterfall and Day-2 Out-of-Time model comparison.")
    _add_figure(doc, "fig6_cfo_net_savings_optimization.png", "Figure 6: CFO Net Economic Savings optimization across decision thresholds.")

    _add_heading(doc, "4. 90-Day Action Plan & Causal Experimentation Gate")
    doc.add_paragraph(
        "Because retrospective observational splits establish predictive lift rather than causal field impact, production rollout must use a "
        f"14-day 15% Randomized Holdout Control Group ({exp['control_tx_14d']:,} control vs {exp['treatment_tx_14d']:,} treatment; "
        f"80% power to detect MDE = {exp['mde_80pct_power_bps']:.2f} bps at α = 0.05) with automated Sample Ratio Mismatch (SRM p > 0.01) checks."
    )
    _add_styled_table(
        doc,
        ["Horizon", "Initiative", "Owner", "Target KPI & Guardrail"],
        [
            ["Days 1–15", "Deploy Zero-Auth (€0.00) velocity & 3DS step-up shield", "Payments Risk Ops", "Cut Zero-Auth fraud from 138.3 bps without >0.5% auth drop"],
            ["Days 16–45", "Shadow-score HistGradientBoosting (τ*=0.95) + 15% Holdout", "Risk ML & Eng", "Verify SRM p > 0.01 & Precision >= 80% in live clearing"],
            ["Days 46–90", "Dynamic Night-Window (00–05) queue SLA & SCD2 policy audit", "Fraud Ops Lead", "Capture >= 70% Night fraud EUR; keep FP friction < €100/day"],
        ],
    )

    return _save_safe(doc, REPORTS_DIR / "Credit_Card_Fraud_Executive_Report_EN.docx")


def build_vietnamese_report(summary: dict, audit: dict) -> Path:
    rec = audit["reconciliation"]
    dist = summary["distribution_forensics"]
    prop = summary["proportion_forensics"]
    kit = summary["kitagawa_mix_shift_day1_to_day2"]["by_amount_tier"]
    mod = summary["temporal_modeling_day2_holdout"]
    opt = mod["optimal_threshold_hgb"]
    exp = mod["experiment_sizing_14d_15pct_holdout"]

    doc = _init_doc(
        "Báo Cáo Điều Hành Phân Tích Rủi Ro Gian Lận Thẻ Tín Dụng",
        "Định Lượng Tổn Thất, Kiểm Định Thống Kê & Tối Ưu Hóa Ngưỡng Cảnh Báo Theo Chi Phí CFO",
        "Báo Cáo Điều Hành Rủi Ro Gian Lận Thẻ (VI) | Bùi Nhất Phong",
    )

    _add_heading(doc, "1. Tóm Tắt Điều Hành (BLUF)")
    _add_callout(
        doc,
        "Kết Luận Trọng Tâm — Triển Khai Mô Hình Chấm Điểm Theo Chi Phí Tại Ngưỡng τ* = 0.95",
        (
            f"Trên tổng số {rec['bronze_rows']:,} giao dịch thanh toán bù trừ (€{rec['gross_volume_eur']:,.2f} tổng giá trị), "
            f"{rec['fraud_count']} giao dịch gian lận đã gây ra €{rec['fraud_volume_eur']:,.2f} rủi ro tổn thất trực tiếp "
            f"(tỷ lệ 17.27 bps về số lượng; 23.90 bps về giá trị). Khi huấn luyện trên Ngày 1 và kiểm thử Out-of-Time trên Ngày 2 "
            f"sau khi loại bỏ trùng lặp, mô hình HistGradientBoosting tại ngưỡng tối ưu τ* = {opt['threshold']:.2f} chỉ phát sinh "
            f"{opt['alerts']} cảnh báo (0.13% lưu lượng), đạt độ chính xác (Precision) {opt['precision']*100:.1f}%, độ phủ (Recall) "
            f"{opt['recall']*100:.1f}% và mang lại €{opt['net_savings_eur']:,.2f} Lợi Ích Ròng trong Ngày 2 "
            f"(bằng {opt['net_savings_eur']/mod['test_fraud_exposure_eur']*100:.1f}% tổng phơi nhiễm Ngày 2) sau khi trừ €{opt['ops_cost_eur']:,.0f} chi phí rà soát và €{opt['friction_cost_eur']:,.0f} chi phí gián đoạn khách hàng."
        ),
    )

    _add_styled_table(
        doc,
        ["Chỉ Số Điều Hành (KPI)", "Giá Trị Xác Thực", "Ý Nghĩa Tài Chính & Thống Kê"],
        [
            ["Tổng Giao Dịch (48 giờ)", f"{rec['bronze_rows']:,} GD", f"Luồng sạch không trùng: {rec['deduplicated_rows']:,} GD (gắn cờ 1,081 dòng trùng)"],
            ["Tổng Giá Trị Giao Dịch", f"€{rec['gross_volume_eur']:,.2f}", f"Trung vị GD hợp lệ €{dist['legit_dedup']['median']:.2f} (IQR €{dist['legit_dedup']['iqr']:.2f})"],
            ["Phơi Nhiễm Gian Lận", f"€{rec['fraud_volume_eur']:,.2f}", f"{rec['fraud_count']} GD gốc | {rec['deduplicated_frauds']} GD duy nhất | Gini = {dist['fraud_dedup']['gini']:.3f}"],
            ["Rủi Ro Zero-Auth (€0.00)", f"{prop['zero_amount_vs_nonzero']['zero_rate_bps']:.1f} bps", f"Cao gấp {prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× GD có giá trị (Wilson CI: 93.8–203.3 bps)"],
            ["Khung Giờ Đêm (00–05)", f"{prop['night_vs_daytime']['night_rate_bps']:.1f} bps", f"Cao gấp {prop['night_vs_daytime']['relative_risk']:.1f}× ban ngày 06–23 (p = 2.64e-35)"],
            ["Tiết Kiệm Ròng Ngày 2 (ML)", f"€{opt['net_savings_eur']:,.2f}", f"Tại τ*={opt['threshold']:.2f}: chặn €{opt['prevented_eur']:,.2f} ({opt['tp']} TP / {opt['fp']} FP)"],
        ],
    )

    _add_heading(doc, "2. Điểm Nghẽn Rủi Ro & Kiểm Định Thống Kê Nâng Cao")
    doc.add_paragraph(
        f"1. Bẫy Trung Bình Trên Dữ Liệu Lệch Phải: Giao dịch gian lận có Trung vị (€{dist['fraud_dedup']['median']:.2f}) thấp hơn "
        f"giao dịch hợp lệ (€{dist['legit_dedup']['median']:.2f}), nhưng Trung bình lại cao gấp 1.4× (€{dist['fraud_dedup']['mean']:.2f} so với €{dist['legit_dedup']['mean']:.2f}). "
        f"Nguyên nhân do hành vi phân cực: kẻ gian vừa thử thẻ €0.00 hàng loạt vừa rút tiền giá trị lớn (Top 20% vụ gian lận chiếm tới {dist['fraud_dedup']['top_20pct_share']*100:.1f}% tổng tiền mất)."
    )
    doc.add_paragraph(
        f"2. Thử Thẻ Zero-Auth (€0.00) & Giao Dịch Trùng Lặp: Giao dịch €0.00 có tỷ lệ gian lận {prop['zero_amount_vs_nonzero']['zero_rate_bps']:.1f} bps "
        f"(gấp {prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× bình thường). Các bản ghi trùng lặp (1,081 dòng) có tỷ lệ gian lận tới {prop['duplicates_vs_unique']['dup_rate_bps']:.1f} bps (gấp {prop['duplicates_vs_unique']['relative_risk']:.1f}×)."
    )
    doc.add_paragraph(
        f"3. Phân Rã Kitagawa Mix-Shift (Ngày 1 -> Ngày 2): Tỷ lệ gian lận giảm {kit['total_change_bps']:+.2f} bps "
        f"(từ {kit['agg_period_0_bps']:.2f} xuống {kit['agg_period_1_bps']:.2f} bps), trong đó {kit['pure_rate_effect_bps']:+.2f} bps là Pure Rate Effect "
        f"và chỉ {kit['mix_shift_effect_bps']:+.2f} bps do Mix-Shift — loại trừ nghịch lý Simpson."
    )

    _add_figure(doc, "fig1_hourly_volume_and_fraud_rate.png", "Hình 1: Lưu lượng giao dịch theo giờ và tỷ lệ gian lận (bps) kèm khoảng tin cậy Wilson 95%.")
    _add_figure(doc, "fig2_amount_tier_risk_and_exposure.png", "Hình 2: Tỷ lệ gian lận (bps) so với tỷ trọng tổn thất EUR theo phân khúc giá trị.")
    _add_figure(doc, "fig5_kitagawa_mix_shift_and_pr_curve.png", "Hình 3: Phân rã Kitagawa Mix-Shift và hiệu năng mô hình Out-of-Time trên Ngày 2.")
    _add_figure(doc, "fig6_cfo_net_savings_optimization.png", "Hình 4: Đường cong tối ưu hóa Lợi Ích Ròng CFO theo ngưỡng quyết định τ.")

    _add_heading(doc, "3. Lộ Trình Hành Động 90 Ngày & Thiết Kế Thử Nghiệm Nhân Quả")
    doc.add_paragraph(
        "Để chứng minh tác động nhân quả thực tế thay vì chỉ dựa trên dữ liệu lịch sử, giai đoạn vận hành sẽ áp dụng nhóm đối chứng "
        f"ngẫu nhiên 15% trong 14 ngày ({exp['control_tx_14d']:,} giao dịch đối chứng vs {exp['treatment_tx_14d']:,} can thiệp; "
        f"độ mạnh thống kê 80% phát hiện MDE = {exp['mde_80pct_power_bps']:.2f} bps tại α = 0.05) kèm kiểm tra Sample Ratio Mismatch (SRM p > 0.01)."
    )
    _add_styled_table(
        doc,
        ["Giai Đoạn", "Hạng Mục Triển Khai", "Phụ Trách", "KPI Mục Tiêu & Rào Chắn"],
        [
            ["Ngày 1–15", "Bật lá chắn xác thực 3DS / giới hạn tốc độ cho GD Zero-Auth (€0.00)", "Vận Hành Rủi Ro", "Giảm gian lận Zero-Auth từ 138.3 bps, không giảm tỷ lệ duyệt > 0.5%"],
            ["Ngày 16–45", "Chạy ngầm HistGradientBoosting (τ*=0.95) + Nhóm đối chứng 15%", "Khoa Học Dữ Liệu", "Đảm bảo SRM p > 0.01 và Precision thực tế >= 80%"],
            ["Ngày 46–90", "Siết SLA xử lý khung giờ Đêm (00–05) & quản trị ngưỡng SCD Type 2", "Trưởng Bộ Phận Fraud", "Chặn >= 70% giá trị gian lận ban đêm; chi phí phiền hà < €100/ngày"],
        ],
    )

    return _save_safe(doc, REPORTS_DIR / "Credit_Card_Fraud_Bao_Cao_Dieu_Hanh_VI.docx")


def build_all_docx_reports() -> list[Path]:
    summary = json.loads((OUTPUTS_DIR / "analytics_summary.json").read_text(encoding="utf-8"))
    audit = json.loads((OUTPUTS_DIR / "data_quality_audit.json").read_text(encoding="utf-8"))
    en_path = build_english_report(summary, audit)
    vi_path = build_vietnamese_report(summary, audit)
    return [en_path, vi_path]


if __name__ == "__main__":
    for p in build_all_docx_reports():
        print(f"Generated DOCX: {p}")
