"""Build Vietnamese 3-Page Martini-Glass Power BI (.pbip + PBIR 2.0.0 + Theme) Report.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PBI_ROOT = PROJECT_ROOT / "bi" / "powerbi_project"
SM_DIR = PBI_ROOT / "CreditCardFraud.SemanticModel"
TMDL_TABLES_DIR = SM_DIR / "definition" / "tables"
REPORT_DIR = PBI_ROOT / "CreditCardFraud.Report"
DEF_DIR = REPORT_DIR / "definition"
PAGES_DIR = DEF_DIR / "pages"
THEME_DIR = REPORT_DIR / "StaticResources" / "RegisteredResources"

SCHEMA_PBIP = "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json"
SCHEMA_PBISM = "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _lit(val: str) -> dict:
    return {"expr": {"Literal": {"Value": val}}}


def _col_field(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _msr_field(entity: str, prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _proj(field: dict, query_ref: str, display_name: str | None = None) -> dict:
    out = {"field": field, "queryRef": query_ref, "nativeQueryRef": display_name or query_ref}
    if display_name:
        out["displayName"] = display_name
    return out


def _container_style(title: str, subtitle: str | None = None, bg_hex: str = "#FFFFFF") -> dict:
    objs: dict = {
        "title": [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": {"solid": {"color": _lit("'#1B365D'")}},
                    "fontSize": _lit("11D"),
                    "bold": _lit("true"),
                }
            }
        ],
        "background": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{bg_hex}'")}},
                    "transparency": _lit("0D"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#E2E8F0'")}},
                    "radius": _lit("8D"),
                }
            }
        ],
    }
    if subtitle:
        objs["subTitle"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{subtitle}'"),
                    "fontColor": {"solid": {"color": _lit("'#64748B'")}},
                    "fontSize": _lit("9D"),
                }
            }
        ]
    return objs


def _make_textbox(
    vid: str, x: int, y: int, w: int, h: int, z: int, headline: str, subline: str
) -> dict:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": headline,
                                            "textStyle": {
                                                "fontWeight": "bold",
                                                "fontSize": "12pt",
                                                "color": "#FFFFFF",
                                            },
                                        }
                                    ]
                                },
                                {
                                    "textRuns": [
                                        {
                                            "value": subline,
                                            "textStyle": {
                                                "fontSize": "9pt",
                                                "color": "#E2E8F0",
                                            },
                                        }
                                    ]
                                },
                            ]
                        }
                    }
                ]
            },
            "visualContainerObjects": {
                "background": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "color": {"solid": {"color": _lit("'#1B365D'")}},
                            "transparency": _lit("0D"),
                        }
                    }
                ],
                "border": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "color": {"solid": {"color": _lit("'#1B365D'")}},
                            "radius": _lit("8D"),
                        }
                    }
                ],
            },
        },
    }


def _make_slicer(
    vid: str, x: int, y: int, w: int, h: int, z: int, entity: str, col: str, title: str
) -> dict:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {
                "queryState": {
                    "Values": {"projections": [_proj(_col_field(entity, col), f"{entity}.{col}")]}
                }
            },
            "objects": {
                "data": [{"properties": {"mode": _lit("'Dropdown'")}}],
                "header": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _container_style(title),
        },
    }


def _make_card(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    entity: str,
    msr: str,
    title: str,
    subtitle: str,
    accent_hex: str = "#1B365D",
) -> dict:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "card",
            "query": {
                "queryState": {
                    "Values": {"projections": [_proj(_msr_field(entity, msr), f"{entity}.{msr}")]}
                }
            },
            "objects": {
                "labels": [
                    {
                        "properties": {
                            "color": {"solid": {"color": _lit(f"'{accent_hex}'")}},
                            "fontSize": _lit("22D"),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _container_style(title, subtitle),
        },
    }


def _make_chart(
    vid: str,
    visual_type: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    cat_entity: str,
    cat_col: str,
    y_entity: str,
    y_msr: str,
    title: str,
    subtitle: str,
    bar_hex: str = "#0072B2",
) -> dict:
    return {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": visual_type,
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            _proj(_col_field(cat_entity, cat_col), f"{cat_entity}.{cat_col}")
                        ]
                    },
                    "Y": {
                        "projections": [_proj(_msr_field(y_entity, y_msr), f"{y_entity}.{y_msr}")]
                    },
                }
            },
            "objects": {
                "dataPoint": [
                    {"properties": {"fill": {"solid": {"color": _lit(f"'{bar_hex}'")}}}}
                ],
                "labels": [{"properties": {"show": _lit("true")}}],
                "legend": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _container_style(title, subtitle),
        },
    }


def _make_table(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    subtitle: str,
    columns: list[tuple[str, str, bool, str]],
) -> dict:
    projections = []
    for entity, prop, is_measure, label in columns:
        field = _msr_field(entity, prop) if is_measure else _col_field(entity, prop)
        projections.append(_proj(field, f"{entity}.{prop}", label))
    return {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projections}}},
            "visualContainerObjects": _container_style(title, subtitle),
        },
    }


def build_pbi_report() -> list[Path]:
    """Generate .pbip, .pbism, .pbir, ExecutiveTheme.json, and 3 Vietnamese PBIR pages."""
    written: list[Path] = []

    # 1. Top-level .pbip and .pbism
    pbip_path = PBI_ROOT / "CreditCardFraud.pbip"
    _write_json(
        pbip_path,
        {
            "$schema": SCHEMA_PBIP,
            "version": "1.0",
            "artifacts": [{"report": {"path": "CreditCardFraud.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    written.append(pbip_path)

    pbism_path = SM_DIR / "definition.pbism"
    _write_json(pbism_path, {"$schema": SCHEMA_PBISM, "version": "4.2"})
    written.append(pbism_path)

    pbir_path = REPORT_DIR / "definition.pbir"
    _write_json(
        pbir_path,
        {
            "$schema": SCHEMA_PBIR,
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../CreditCardFraud.SemanticModel"}},
        },
    )
    written.append(pbir_path)

    # 2. Theme JSON (60-30-10 + Okabe-Ito)
    theme_path = THEME_DIR / "ExecutiveTheme.json"
    _write_json(
        theme_path,
        {
            "name": "ExecutiveDashboardMasteryVI",
            "dataColors": [
                "#1B365D",
                "#0072B2",
                "#D55E00",
                "#E69F00",
                "#009E73",
                "#56B4E9",
                "#CC79A7",
                "#64748B",
            ],
            "background": "#F1F5F9",
            "foreground": "#0F172A",
            "tableAccent": "#1B365D",
            "good": "#009E73",
            "neutral": "#E69F00",
            "bad": "#D55E00",
            "visualStyles": {
                "*": {
                    "*": {
                        "background": [
                            {"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}
                        ],
                        "border": [
                            {
                                "show": True,
                                "color": {"solid": {"color": "#E2E8F0"}},
                                "radius": 8,
                            }
                        ],
                    }
                }
            },
        },
    )
    written.append(theme_path)

    # 3. Report metadata
    version_path = DEF_DIR / "version.json"
    _write_json(version_path, {"$schema": SCHEMA_VERSION, "version": "2.0.0"})
    written.append(version_path)

    report_path = DEF_DIR / "report.json"
    _write_json(
        report_path,
        {
            "$schema": SCHEMA_REPORT,
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": "5.59",
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "ExecutiveTheme.json",
                    "reportVersionAtImport": "5.59",
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "SharedResources",
                    "type": "SharedResources",
                    "items": [
                        {
                            "name": "CY24SU10",
                            "path": "BaseThemes/CY24SU10.json",
                            "type": "BaseTheme",
                        }
                    ],
                },
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "ExecutiveTheme.json",
                            "path": "ExecutiveTheme.json",
                            "type": "CustomTheme",
                        }
                    ],
                },
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )
    written.append(report_path)

    page_specs = [
        ("TongQuanDieuHanh", "1. Tổng Quan Điều Hành"),
        ("PhanTichNguyenNhan", "2. Nguyên Nhân & Mô Hình ML"),
        ("BangDiemVaChiTiet", "3. Bảng Điểm & Chi Tiết"),
    ]
    pages_meta_path = PAGES_DIR / "pages.json"
    _write_json(
        pages_meta_path,
        {
            "$schema": SCHEMA_PAGES,
            "pageOrder": [p[0] for p in page_specs],
            "activePageName": page_specs[0][0],
        },
    )
    written.append(pages_meta_path)

    # Page definitions
    for pid, display_name in page_specs:
        p_path = PAGES_DIR / pid / "page.json"
        _write_json(
            p_path,
            {
                "$schema": SCHEMA_PAGE,
                "name": pid,
                "displayName": display_name,
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
                "objects": {
                    "background": [
                        {
                            "properties": {
                                "color": {"solid": {"color": _lit("'#F1F5F9'")}},
                                "transparency": _lit("0D"),
                            }
                        }
                    ]
                },
            },
        )
        written.append(p_path)

    # ================= PAGE 1: TỔNG QUAN ĐIỀU HÀNH (STEM / BLUF) =================
    p1_visuals = [
        _make_textbox(
            "p1_header",
            16,
            16,
            696,
            64,
            0,
            "RỦI RO GIAN LẬN THẺ TÍN DỤNG | KẾT LUẬN ĐIỀU HÀNH (BLUF)",
            "284.807 GD (€25,16M) ghi nhận €60.128 phơi nhiễm; Zero-Auth (€0,00) rủi ro gấp 8,7× & ngưỡng ML τ*=0,95 tiết kiệm ròng €13.832.",
        ),
        _make_slicer("p1_slicer_day", 728, 16, 168, 64, 1, "dim_date", "day_label_vi", "Ngày Giao Dịch"),
        _make_slicer("p1_slicer_win", 908, 16, 172, 64, 2, "dim_time_bucket", "time_window_vi", "Khung Giờ"),
        _make_slicer("p1_slicer_tier", 1092, 16, 172, 64, 3, "dim_amount_tier", "tier_label_vi", "Phân Khúc Tiền"),
        _make_card(
            "p1_ban_vol",
            16,
            96,
            300,
            104,
            4,
            "fact_transactions",
            "Tổng Giá Trị (EUR)",
            "TỔNG GIÁ TRỊ THANH TOÁN (48H)",
            "284.807 GD | Trung vị €22,00 (Gini 0,754)",
            "#1B365D",
        ),
        _make_card(
            "p1_ban_exp",
            332,
            96,
            300,
            104,
            5,
            "fact_transactions",
            "Phơi Nhiễm Gian Lận (EUR)",
            "PHƠI NHIỄM GIAN LẬN TRỰC TIẾP",
            "492 vụ | Top 20% vụ chiếm 82,0% tiền mất",
            "#D55E00",
        ),
        _make_card(
            "p1_ban_rate",
            648,
            96,
            300,
            104,
            6,
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "TỶ LỆ GIAN LẬN (BPS = 0,01%)",
            "Zero-Auth 138,3 bps (8,7×) | Đêm 48,2 bps",
            "#D55E00",
        ),
        _make_card(
            "p1_ban_sav",
            964,
            96,
            300,
            104,
            7,
            "mart_cfo_threshold_curve",
            "Lợi Ích Ròng Tối Đa (EUR)",
            "TIẾT KIỆM RÒNG ML NGÀY 2 (τ*=0,95)",
            "182 cảnh báo | Prec 81,3% | Rec 73,6%",
            "#009E73",
        ),
        _make_chart(
            "p1_chart_tier_rate",
            "clusteredBarChart",
            16,
            216,
            616,
            236,
            8,
            "dim_amount_tier",
            "tier_label_vi",
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Zero-Auth (€0,00) Đạt Đỉnh 138,3 bps — Gấp 8,7× GD Có Giá Trị",
            "Tỷ lệ gian lận (bps) theo phân khúc | Zero-Auth (n=25*) & Giá trị cao (n=9*) cần theo dõi Wilson CI",
            "#D55E00",
        ),
        _make_chart(
            "p1_chart_tier_eur",
            "clusteredBarChart",
            648,
            216,
            616,
            236,
            9,
            "dim_amount_tier",
            "tier_label_vi",
            "fact_transactions",
            "Phơi Nhiễm Gian Lận (EUR)",
            "Phân Khúc Lớn & Cao (> €250) Chiếm 74% Phơi Nhiễm EUR",
            "Tổng giá trị tổn thất gian lận (EUR) tập trung ở nhóm €250–€1.000 và > €1.000",
            "#0072B2",
        ),
        _make_chart(
            "p1_chart_hourly",
            "lineChart",
            16,
            468,
            1248,
            236,
            10,
            "dim_time_bucket",
            "hour_index",
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Khung Giờ Đêm (00–05) Rủi Ro Gấp 3,5× Với Đỉnh Tại Giờ 2 (133 bps) & Giờ 26 (205 bps)",
            "Diễn biến 48 giờ liên tục (0–23: Ngày 1, 24–47: Ngày 2) | Đường nền toàn danh mục = 17,27 bps",
            "#1B365D",
        ),
    ]
    for v in p1_visuals:
        vp = PAGES_DIR / "TongQuanDieuHanh" / "visuals" / v["name"] / "visual.json"
        _write_json(vp, v)
        written.append(vp)

    # ================= PAGE 2: NGUYÊN NHÂN & MÔ HÌNH ML =================
    p2_visuals = [
        _make_textbox(
            "p2_header",
            16,
            16,
            696,
            64,
            0,
            "NGUYÊN NHÂN PCA, PHÂN RÃ KITAGAWA & TỐI ƯU HÓA NGƯỠNG CFO",
            "Kiểm định Mann-Whitney + BH-FDR (27/30 tín hiệu đạt q < 0,05) & Đánh giá Out-of-Time Ngày 2 không rò rỉ dữ liệu.",
        ),
        _make_slicer("p2_slicer_day", 728, 16, 168, 64, 1, "dim_date", "day_label_vi", "Ngày Giao Dịch"),
        _make_slicer("p2_slicer_tier", 908, 16, 172, 64, 2, "dim_amount_tier", "tier_label_vi", "Phân Khúc Tiền"),
        _make_slicer("p2_slicer_dup", 1092, 16, 172, 64, 3, "fact_transactions", "dup_status_vi", "Trạng Thái Trùng"),
        _make_chart(
            "p2_chart_pca",
            "clusteredBarChart",
            16,
            96,
            616,
            296,
            4,
            "mart_pca_effect_sizes",
            "feature_name",
            "mart_pca_effect_sizes",
            "Độ Lớn Cliff Delta",
            "PCA L2 Norm, V14, V4, V12 & V11 Phân Tách Mạnh Nhất (|δ| > 0,80)",
            "Top 10 tín hiệu theo |Cliff's Delta| sau hiệu chỉnh Benjamini-Hochberg FDR (q < 0,001)",
            "#0072B2",
        ),
        _make_chart(
            "p2_chart_kitagawa",
            "clusteredColumnChart",
            648,
            96,
            616,
            296,
            5,
            "mart_kitagawa_decomposition",
            "step_label_vi",
            "mart_kitagawa_decomposition",
            "Giá Trị Kitagawa (bps)",
            "Phân Rã Kitagawa: Giảm -4,45 bps Ngày 2 Do Pure Rate Effect (-4,39 bps)",
            "Loại trừ nghịch lý Simpson: thay đổi cơ cấu phân khúc chỉ tác động -0,06 bps",
            "#1B365D",
        ),
        _make_chart(
            "p2_chart_cfo_net",
            "lineChart",
            16,
            408,
            616,
            296,
            6,
            "mart_cfo_threshold_curve",
            "threshold",
            "mart_cfo_threshold_curve",
            "Lợi Ích Ròng CFO (EUR)",
            "Ngưỡng Tối Ưu τ* = 0,95 Đạt Đỉnh Tiết Kiệm Ròng €13.832 (Ngày 2)",
            "Net Savings = Gian lận chặn được - (€5,00 × Cảnh báo) - (€2,50 × Dương tính giả)",
            "#009E73",
        ),
        _make_chart(
            "p2_chart_cfo_prev",
            "lineChart",
            648,
            408,
            616,
            296,
            7,
            "mart_cfo_threshold_curve",
            "threshold",
            "mart_cfo_threshold_curve",
            "Gian Lận Chặn Được (EUR)",
            "Giá Trị Gian Lận Chặn Được Theo Ngưỡng τ (Tổng Phơi Nhiễm Ngày 2: €26.122)",
            "Ngưỡng thấp tăng giá trị chặn nhưng đẩy chi phí rà soát & phiền hà vượt lợi ích ròng",
            "#D55E00",
        ),
    ]
    for v in p2_visuals:
        vp = PAGES_DIR / "PhanTichNguyenNhan" / "visuals" / v["name"] / "visual.json"
        _write_json(vp, v)
        written.append(vp)

    # ================= PAGE 3: BẢNG ĐIỂM & CHI TIẾT (THE BOWL) =================
    p3_visuals = [
        _make_textbox(
            "p3_header",
            16,
            16,
            696,
            64,
            0,
            "BẢNG ĐIỂM RỦI RO CHI TIẾT & RÀO CHẮN MẪU NHỎ (n < 30)",
            "Tra cứu tự phục vụ theo khung giờ, phân khúc giá trị, khoảng tin cậy Wilson 95% và trạng thái trùng lặp.",
        ),
        _make_slicer("p3_slicer_day", 728, 16, 168, 64, 1, "dim_date", "day_label_vi", "Ngày Giao Dịch"),
        _make_slicer("p3_slicer_win", 908, 16, 172, 64, 2, "dim_time_bucket", "time_window_vi", "Khung Giờ"),
        _make_slicer("p3_slicer_dup", 1092, 16, 172, 64, 3, "fact_transactions", "dup_status_vi", "Trạng Thái Trùng"),
        _make_chart(
            "p3_chart_win",
            "clusteredBarChart",
            16,
            96,
            616,
            264,
            4,
            "dim_time_bucket",
            "time_window_vi",
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Khung Giờ Đêm (00–05) Đạt 48,2 bps — Cao Gấp 3,5× Ban Ngày",
            "Chi-Square p = 2,64e-35 | Cần SLA cảnh báo ưu tiên cho ca trực đêm",
            "#D55E00",
        ),
        _make_chart(
            "p3_chart_cnt",
            "clusteredBarChart",
            648,
            96,
            616,
            264,
            5,
            "dim_amount_tier",
            "tier_label_vi",
            "fact_transactions",
            "Số Vụ Gian Lận",
            "Số Vụ Gian Lận Tập Trung Ở Nhóm Vi Mô (€0,01–€10) & Trung Bình",
            "Kiểm tra ngưỡng n >= 30 trước khi xếp hạng tỷ lệ ngoại lệ",
            "#1B365D",
        ),
        _make_table(
            "p3_table_scorecard",
            16,
            376,
            1248,
            328,
            6,
            "Bảng Điểm Thống Kê Rủi Ro Theo Phân Khúc Giá Trị (Kèm Wilson 95% CI & Rào Chắn Mẫu Nhỏ)",
            "Tác giả: Bùi Nhất Phong (bnphongdata) | Quy tắc 4 luật ngữ nghĩa DAX: DIVIDE an toàn & Single-Direction Star Schema",
            [
                ("dim_amount_tier", "tier_label_vi", False, "Phân Khúc Giá Trị"),
                ("fact_transactions", "Tổng Giao Dịch", True, "Tổng Giao Dịch"),
                ("fact_transactions", "Số Vụ Gian Lận", True, "Số Vụ Gian Lận"),
                ("fact_transactions", "Phơi Nhiễm Gian Lận (EUR)", True, "Phơi Nhiễm (EUR)"),
                ("fact_transactions", "Tỷ Trọng Phơi Nhiễm %", True, "% Tổn Thất"),
                ("fact_transactions", "Tỷ Lệ Gian Lận (bps)", True, "Tỷ Lệ (bps)"),
                ("fact_transactions", "Wilson CI Hạ (bps)", True, "Wilson Hạ (bps)"),
                ("fact_transactions", "Wilson CI Thượng (bps)", True, "Wilson Thượng (bps)"),
                ("fact_transactions", "Chênh Lệch So Với Nền (bps)", True, "Δ So Với Nền"),
                ("fact_transactions", "Cảnh Báo Mẫu Nhỏ", True, "Độ Tin Cậy Mẫu"),
            ],
        ),
    ]
    for v in p3_visuals:
        vp = PAGES_DIR / "BangDiemVaChiTiet" / "visuals" / v["name"] / "visual.json"
        _write_json(vp, v)
        written.append(vp)

    return written


def validate_pbir_and_tmdl() -> dict:
    """Validate JSON structure, PBIR 2.0.0 schema guardrails, bounds, and TMDL bindings."""
    # 1. Parse available columns and measures from exported TMDL files
    tmdl_columns: dict[str, set[str]] = {}
    tmdl_measures: dict[str, set[str]] = {}
    for tmdl_file in TMDL_TABLES_DIR.glob("*.tmdl"):
        tbl = tmdl_file.stem
        tmdl_columns[tbl] = set()
        tmdl_measures[tbl] = set()
        for line in tmdl_file.read_text(encoding="utf-8").splitlines():
            m_col = re.match(r"^\tcolumn\s+'?([^']+?)'?\s*$", line)
            if m_col:
                tmdl_columns[tbl].add(m_col.group(1).strip())
            m_msr = re.match(r"^\tmeasure\s+'?([^'=]+?)'?\s*=", line)
            if m_msr:
                tmdl_measures[tbl].add(m_msr.group(1).strip())

    # 2. Validate every JSON file under PBI_ROOT
    checked_json = 0
    checked_visuals = 0
    missing_bindings: list[str] = []
    schema_errors: list[str] = []

    for jf in PBI_ROOT.rglob("*.json"):
        if ".pbi" in jf.parts:
            continue
        data = json.loads(jf.read_text(encoding="utf-8"))
        checked_json += 1

        if jf.name == "visual.json":
            checked_visuals += 1
            if "$schema" not in data:
                schema_errors.append(f"Missing root $schema in {jf}")
            if "$schema" in data.get("visual", {}):
                schema_errors.append(f"Forbidden nested visual.$schema in {jf}")

            pos = data.get("position", {})
            if pos.get("x", 0) + pos.get("width", 0) > 1280 or pos.get("y", 0) + pos.get("height", 0) > 720:
                schema_errors.append(f"Out of 1280x720 bounds in {jf}: {pos}")

            # Verify every Column & Measure binding against TMDL
            qs = data.get("visual", {}).get("query", {}).get("queryState", {})
            for bucket, b_obj in qs.items():
                for proj in b_obj.get("projections", []):
                    fld = proj.get("field", {})
                    if "Column" in fld:
                        ent = fld["Column"]["Expression"]["SourceRef"]["Entity"]
                        prop = fld["Column"]["Property"]
                        if prop not in tmdl_columns.get(ent, set()):
                            missing_bindings.append(f"{jf.name}[{bucket}]: Column {ent}[{prop}]")
                    elif "Measure" in fld:
                        ent = fld["Measure"]["Expression"]["SourceRef"]["Entity"]
                        prop = fld["Measure"]["Property"]
                        if prop not in tmdl_measures.get(ent, set()):
                            missing_bindings.append(f"{jf.name}[{bucket}]: Measure {ent}[{prop}]")

    assert not schema_errors, f"PBIR schema errors: {schema_errors}"
    assert not missing_bindings, f"Missing TMDL bindings: {missing_bindings}"
    return {
        "checked_json_files": checked_json,
        "checked_visuals": checked_visuals,
        "tmdl_tables": len(tmdl_columns),
        "schema_errors": 0,
        "missing_bindings": 0,
        "validation_passed": True,
    }


if __name__ == "__main__":
    files = build_pbi_report()
    print(f"Generated {len(files)} PBIR/PBIP files.")
    res = validate_pbir_and_tmdl()
    print(json.dumps(res, indent=2))
