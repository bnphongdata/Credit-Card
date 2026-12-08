"""Bilingual (EN & VI) Executive DOCX Report Generator — Concise, Direct, Zero Jargon.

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


def _add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    r1 = p.add_run(lead)
    r1.bold = True
    r1.font.size = Pt(10.0)
    r1.font.color.rgb = NAVY_RGB
    r2 = p.add_run(text)
    r2.font.size = Pt(10.0)
    r2.font.color.rgb = DARK_RGB


def _add_figure(doc: Document, filename: str, caption: str) -> None:
    fig_path = FIGURES_DIR / filename
    if fig_path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(fig_path), width=Inches(6.2))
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
    fr = ftr.add_run("Tác giả / Author: Bùi Nhất Phong (bnphongdata)")
    fr.font.size = Pt(8.5)
    fr.font.color.rgb = SLATE_RGB

    p_title = doc.add_paragraph()
    p_title.space_before = Pt(32)
    rt = p_title.add_run(title)
    rt.bold = True
    rt.font.size = Pt(21)
    rt.font.color.rgb = NAVY_RGB

    p_sub = doc.add_paragraph()
    rs = p_sub.add_run(subtitle)
    rs.font.size = Pt(12)
    rs.font.color.rgb = SLATE_RGB

    p_meta = doc.add_paragraph()
    rm = p_meta.add_run("Bùi Nhất Phong (bnphongdata)  |  Polars, DuckDB, Star Schema & Scikit-Learn")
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
        "Credit Card Fraud Analysis Report",
        "Key Findings, Risk Drivers, Model Performance & Recommended Actions",
        "Credit Card Fraud Analysis (EN) | Bùi Nhất Phong",
    )

    _add_heading(doc, "1. Key Takeaways")
    _add_callout(
        doc,
        "Summary: Catch 73.6% of Fraud Value While Alerting Only 0.13% of Transactions",
        (
            f"Out of {rec['bronze_rows']:,} card transactions totaling €{rec['gross_volume_eur']:,.2f}, "
            f"{rec['fraud_count']} were fraudulent, totaling €{rec['fraud_volume_eur']:,.2f} in fraud losses "
            f"(0.17% of transactions; 0.24% of total value). Testing our model on Day 2 unseen data "
            f"(without duplicate rows), setting the alert threshold at τ* = {opt['threshold']:.2f} flags just "
            f"{opt['alerts']} transactions, catches {opt['recall']*100:.1f}% of fraud cases ({opt['precision']*100:.1f}% accuracy), "
            f"and saves €{opt['net_savings_eur']:,.2f} net after €{opt['ops_cost_eur']:,.0f} review cost and €{opt['friction_cost_eur']:,.0f} false-alarm cost."
        ),
    )

    _add_styled_table(
        doc,
        ["Metric", "Value", "What It Means"],
        [
            ["Total Transactions (48h)", f"{rec['bronze_rows']:,}", f"{rec['deduplicated_rows']:,} unique rows ({rec['exact_duplicates_flagged']:,} exact duplicates flagged)"],
            ["Total Transaction Value", f"€{rec['gross_volume_eur']:,.2f}", f"Typical valid payment (median): €{dist['legit_dedup']['median']:.2f}"],
            ["Total Fraud Losses", f"€{rec['fraud_volume_eur']:,.2f}", f"{rec['fraud_count']} cases total ({rec['deduplicated_frauds']} unique); Top 20% cases = 82.0% of losses"],
            ["€0.00 Card-Test Fraud Rate", f"{prop['zero_amount_vs_nonzero']['zero_rate_bps']/100:.2f}%", f"{prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× higher than paid transactions (p = 1.89e-35)"],
            ["Night Hours (00:00–05:59)", f"{prop['night_vs_daytime']['night_rate_bps']/100:.2f}%", f"{prop['night_vs_daytime']['relative_risk']:.1f}× higher fraud rate than daytime (p = 2.64e-35)"],
            ["Day-2 Net Savings (ML)", f"€{opt['net_savings_eur']:,.2f}", f"At τ*={opt['threshold']:.2f}: blocks €{opt['prevented_eur']:,.2f} ({opt['tp']} caught / {opt['fp']} false alarms)"],
        ],
    )

    _add_heading(doc, "2. Where Fraud Happens Most")
    _add_bullet(
        doc,
        "Two-speed fraud pattern (€0 tests + big cash-outs): ",
        f"Half of all fraud cases are under €{dist['fraud_dedup']['median']:.2f} (lower than the valid median of €{dist['legit_dedup']['median']:.2f}; "
        f"95% CI diff: €{boot_m['ci_low']:.2f} to €{boot_m['ci_high']:.2f}), yet the fraud average is €{dist['fraud_dedup']['mean']:.2f} because a small share of large thefts (> €250) cause 74.0% of total money lost.",
    )
    _add_bullet(
        doc,
        "€0.00 card-testing & duplicate bursts: ",
        f"Zero-euro authorization checks have a {prop['zero_amount_vs_nonzero']['zero_rate_bps']:.1f} bps fraud rate "
        f"({prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× normal). Exact duplicate rows ({rec['exact_duplicates_flagged']:,} rows) "
        f"also carry {prop['duplicates_vs_unique']['dup_rate_bps']:.1f} bps fraud ({prop['duplicates_vs_unique']['relative_risk']:.1f}× unique rows).",
    )
    _add_bullet(
        doc,
        "Nighttime vulnerability: ",
        "Hours 00:00–05:59 carry only 8.4% of volume but 3.5× the fraud rate of daytime hours, spiking sharply around 02:00 AM (Hour 2 and Hour 26).",
    )
    _add_bullet(
        doc,
        "Day 1 vs. Day 2 drop is real: ",
        f"Fraud fell by {kit['total_change_bps']:+.2f} bps on Day 2. Kitagawa decomposition confirms {kit['pure_rate_effect_bps']:+.2f} bps is an actual drop in fraud rate, not just a shift in ticket sizes ({kit['mix_shift_effect_bps']:+.2f} bps).",
    )

    _add_figure(doc, "fig1_hourly_volume_and_fraud_rate.png", "Figure 1: Transaction volume vs. fraud rate by hour (48h window).")
    _add_figure(doc, "fig2_amount_tier_risk_and_exposure.png", "Figure 2: Fraud rate vs. share of money lost by transaction amount.")
    _add_figure(doc, "fig3_ticket_distribution_and_lorenz.png", "Figure 3: Transaction amount distribution and loss concentration.")
    _add_figure(doc, "fig4_pca_forensic_effect_sizes.png", "Figure 4: Top 10 features separating fraud from normal transactions.")

    _add_heading(doc, "3. Model Performance & Cost Optimization")
    doc.add_paragraph(
        f"Trained strictly on Day 1 unique transactions (n = {mod['train_rows_day1_dedup']:,}) and tested on Day 2 (n = {mod['test_rows_day2_dedup']:,}, "
        f"€{mod['test_fraud_exposure_eur']:,.2f} in fraud), supervised ML strongly outperforms simple anomaly distance (PR-AUC 0.734 vs. 0.093)."
    )
    _add_styled_table(
        doc,
        ["Model", "PR-AUC", "ROC-AUC", "Caught @ Top 0.1% Alerts", "Caught @ Top 0.5% Alerts"],
        [
            [
                m["model"],
                f"{m['pr_auc']:.4f}",
                f"{m['roc_auc']:.4f}",
                f"{m['alert_budgets']['top_0.1pct']['recall']*100:.1f}% ({m['alert_budgets']['top_0.1pct']['precision']*100:.1f}% accurate)",
                f"{m['alert_budgets']['top_0.5pct']['recall']*100:.1f}% ({m['alert_budgets']['top_0.5pct']['precision']*100:.1f}% accurate)",
            ]
            for m in mod["models"]
        ],
    )
    _add_figure(doc, "fig5_kitagawa_mix_shift_and_pr_curve.png", "Figure 5: Day 1 to Day 2 rate change and Out-of-Time model comparison.")
    _add_figure(doc, "fig6_cfo_net_savings_optimization.png", "Figure 6: Net savings vs. review/friction costs across thresholds.")

    _add_heading(doc, "4. Conclusion & What to Do Next")
    _add_bullet(
        doc,
        "1. Turn on the ML score gate at τ* = 0.95: ",
        "Route transactions scoring ≥ 0.95 to automated step-up verification or review. This flags ~0.13% of traffic while keeping accuracy above 80% and capturing ~74% of fraud cases.",
    )
    _add_bullet(
        doc,
        "2. Block or rate-limit €0.00 card-testing & exact duplicates: ",
        "Require 3DS verification or strict velocity limits whenever a card sends repeated €0.00 checks or identical duplicate payloads within seconds.",
    )
    _add_bullet(
        doc,
        "3. Tighten overnight rules (00:00–05:59) for > €250 tickets: ",
        "Apply lower review thresholds during night hours for transactions above €250, since night hours have 3.5× higher risk and tickets > €250 drive 74% of money lost.",
    )
    _add_bullet(
        doc,
        "4. Verify live impact with a 15% holdout group: ",
        f"Before full rollout, keep a random 15% control group for ~14 days ({exp['control_tx_14d']:,} control vs. {exp['treatment_tx_14d']:,} treatment; "
        f"detects ≥ {exp['mde_80pct_power_bps']:.2f} bps change) to confirm real fraud reduction without hurting genuine customer approvals.",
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
        "Báo Cáo Phân Tích Gian Lận Thẻ Tín Dụng",
        "Tóm Tắt Số Liệu, Điểm Rủi Ro Chính & Đề Xuất Hành Động",
        "Báo Cáo Gian Lận Thẻ Tín Dụng (VI) | Bùi Nhất Phong",
    )

    _add_heading(doc, "1. Tóm Tắt Nhanh")
    _add_callout(
        doc,
        "Kết Quả Chính: Chặn 73,6% Vụ Gian Lận Chỉ Với 0,13% Lượng Cảnh Báo",
        (
            f"Trong {rec['bronze_rows']:,} giao dịch thẻ (tổng giá trị €{rec['gross_volume_eur']:,.2f}), "
            f"có {rec['fraud_count']} giao dịch gian lận gây thiệt hại €{rec['fraud_volume_eur']:,.2f} "
            f"(chiếm 0,17% số giao dịch và 0,24% tổng tiền). Khi huấn luyện mô hình trên Ngày 1 và kiểm tra trên Ngày 2 "
            f"(đã bỏ các dòng trùng lặp), ngưỡng điểm τ* = {opt['threshold']:.2f} chỉ cần kiểm tra {opt['alerts']} giao dịch, "
            f"bắt đúng {opt['recall']*100:.1f}% số vụ gian lận (độ chính xác {opt['precision']*100:.1f}%), giúp tiết kiệm ròng "
            f"€{opt['net_savings_eur']:,.2f} sau khi trừ €{opt['ops_cost_eur']:,.0f} chi phí rà soát và €{opt['friction_cost_eur']:,.0f} chi phí làm phiền khách hàng."
        ),
    )

    _add_styled_table(
        doc,
        ["Chỉ Số Chính", "Số Liệu Thực Tế", "Ý Nghĩa Ngắn Gọn"],
        [
            ["Tổng số giao dịch (48 giờ)", f"{rec['bronze_rows']:,} GD", f"{rec['deduplicated_rows']:,} GD không trùng ({rec['exact_duplicates_flagged']:,} dòng trùng lặp)"],
            ["Tổng số tiền giao dịch", f"€{rec['gross_volume_eur']:,.2f}", f"Mức tiền phổ biến (trung vị) của GD hợp lệ: €{dist['legit_dedup']['median']:.2f}"],
            ["Tổng tiền bị gian lận", f"€{rec['fraud_volume_eur']:,.2f}", f"{rec['fraud_count']} vụ ({rec['deduplicated_frauds']} vụ duy nhất); 20% vụ lớn nhất chiếm 82,0% tiền mất"],
            ["Giao dịch thử thẻ €0,00", f"{prop['zero_amount_vs_nonzero']['zero_rate_bps']/100:.2f}%", f"Rủi ro gấp {prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× giao dịch có trả tiền (p = 1.89e-35)"],
            ["Khung giờ đêm (00:00–05:59)", f"{prop['night_vs_daytime']['night_rate_bps']/100:.2f}%", f"Tỷ lệ gian lận gấp {prop['night_vs_daytime']['relative_risk']:.1f}× ban ngày (p = 2.64e-35)"],
            ["Tiền tiết kiệm ròng Ngày 2", f"€{opt['net_savings_eur']:,.2f}", f"Tại τ*={opt['threshold']:.2f}: chặn €{opt['prevented_eur']:,.2f} ({opt['tp']} đúng / {opt['fp']} báo nhầm)"],
        ],
    )

    _add_heading(doc, "2. Gian Lận Tập Trung Ở Đâu?")
    _add_bullet(
        doc,
        "Kẻ gian vừa thử thẻ nhỏ vừa rút khoản lớn: ",
        f"Một nửa số vụ gian lận có giá trị dưới €{dist['fraud_dedup']['median']:.2f} (thấp hơn mức €{dist['legit_dedup']['median']:.2f} của khách thật), "
        f"nhưng số tiền gian lận trung bình lại cao tới €{dist['fraud_dedup']['mean']:.2f} vì các giao dịch trên €250 chiếm tới 74,0% tổng tiền bị mất.",
    )
    _add_bullet(
        doc,
        "Giao dịch 0 đồng (€0,00) & gửi lặp lại bất thường: ",
        f"Các lệnh kiểm tra thẻ €0,00 có tỷ lệ gian lận tới {prop['zero_amount_vs_nonzero']['zero_rate_bps']:.1f} bps "
        f"(gấp {prop['zero_amount_vs_nonzero']['relative_risk']:.1f}× bình thường). Nhóm {rec['exact_duplicates_flagged']:,} dòng trùng lặp y hệt nhau "
        f"cũng có tỷ lệ gian lận gấp {prop['duplicates_vs_unique']['relative_risk']:.1f}× giao dịch bình thường.",
    )
    _add_bullet(
        doc,
        "Ban đêm (00:00–05:59) là khung giờ rủi ro nhất: ",
        "Chỉ chiếm 8,4% lượng giao dịch nhưng tỷ lệ gian lận cao gấp 3,5 lần ban ngày, đặc biệt tăng vọt quanh 2 giờ sáng (Giờ thứ 2 và Giờ thứ 26).",
    )
    _add_bullet(
        doc,
        "Tỷ lệ gian lận Ngày 2 giảm thực chất: ",
        f"Ngày 2 giảm {kit['total_change_bps']:+.2f} bps so với Ngày 1; kiểm tra Kitagawa cho thấy mức giảm đến từ việc tỷ lệ gian lận giảm thật ({kit['pure_rate_effect_bps']:+.2f} bps), không phải do lệch cơ cấu đơn hàng.",
    )

    _add_figure(doc, "fig1_hourly_volume_and_fraud_rate.png", "Hình 1: Lượng giao dịch và tỷ lệ gian lận theo từng giờ (48 giờ).")
    _add_figure(doc, "fig2_amount_tier_risk_and_exposure.png", "Hình 2: Tỷ lệ gian lận và tỷ trọng tiền bị mất theo mức giá trị giao dịch.")
    _add_figure(doc, "fig3_ticket_distribution_and_lorenz.png", "Hình 3: Phân bố số tiền giao dịch và mức độ tập trung thiệt hại.")
    _add_figure(doc, "fig4_pca_forensic_effect_sizes.png", "Hình 4: Top 10 đặc trưng phân biệt rõ nhất giữa giao dịch gian lận và hợp lệ.")

    _add_heading(doc, "3. Hiệu Quả Mô Hình & Chi Phí Vận Hành")
    doc.add_paragraph(
        f"Mô hình được huấn luyện trên Ngày 1 ({mod['train_rows_day1_dedup']:,} GD) và kiểm tra độc lập trên Ngày 2 ({mod['test_rows_day2_dedup']:,} GD, "
        f"tổng tiền gian lận €{mod['test_fraud_exposure_eur']:,.2f}). Mô hình học có giám sát vượt trội hẳn cách đo khoảng cách bất thường đơn thuần (PR-AUC 0,734 so với 0,093)."
    )
    _add_styled_table(
        doc,
        ["Mô Hình", "PR-AUC", "ROC-AUC", "Bắt Đúng @ Top 0,1% Cảnh Báo", "Bắt Đúng @ Top 0,5% Cảnh Báo"],
        [
            [
                m["model"],
                f"{m['pr_auc']:.4f}",
                f"{m['roc_auc']:.4f}",
                f"{m['alert_budgets']['top_0.1pct']['recall']*100:.1f}% (chính xác {m['alert_budgets']['top_0.1pct']['precision']*100:.1f}%)",
                f"{m['alert_budgets']['top_0.5pct']['recall']*100:.1f}% (chính xác {m['alert_budgets']['top_0.5pct']['precision']*100:.1f}%)",
            ]
            for m in mod["models"]
        ],
    )
    _add_figure(doc, "fig5_kitagawa_mix_shift_and_pr_curve.png", "Hình 5: So sánh thay đổi Ngày 1–2 và hiệu năng các mô hình trên Ngày 2.")
    _add_figure(doc, "fig6_cfo_net_savings_optimization.png", "Hình 6: Số tiền tiết kiệm ròng theo ngưỡng cảnh báo τ.")

    _add_heading(doc, "4. Kết Luận & Những Việc Cần Làm")
    _add_bullet(
        doc,
        "1. Áp dụng ngưỡng cảnh báo ML tại τ* = 0,95: ",
        "Đưa các giao dịch có điểm rủi ro ≥ 0,95 vào bước xác thực bổ sung (OTP/3DS) hoặc rà soát. Mức này chỉ chạm 0,13% giao dịch nhưng bắt được ~74% vụ gian lận với độ chính xác trên 80%.",
    )
    _add_bullet(
        doc,
        "2. Chặn hoặc yêu cầu xác thực ngay với lệnh €0,00 và giao dịch gửi lặp: ",
        "Siết giới hạn tần suất (rate-limit) và bắt buộc 3DS khi một thẻ phát sinh liên tiếp lệnh €0,00 hoặc gửi trùng lặp dữ liệu trong thời gian ngắn.",
    )
    _add_bullet(
        doc,
        "3. Siết kiểm tra vào ban đêm (00:00–05:59) cho giao dịch trên €250: ",
        "Ưu tiên xử lý nhanh và hạ ngưỡng cảnh báo vào khung giờ đêm đối với các giao dịch > €250, vì ban đêm rủi ro gấp 3,5× và nhóm > €250 chiếm tới 74% tổng tiền thất thoát.",
    )
    _add_bullet(
        doc,
        "4. Chạy thử nghiệm đối chứng 15% trước khi bật toàn bộ: ",
        f"Giữ 15% lưu lượng ngẫu nhiên theo luật cũ làm nhóm đối chứng trong ~2 tuần ({exp['control_tx_14d']:,} GD đối chứng) để đo chính xác mức giảm gian lận thực tế mà không làm tụt tỷ lệ thanh toán thành công của khách thật.",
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
