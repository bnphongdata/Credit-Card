"""Build Vietnamese 3-Page Bento-Grid Power BI (.pbip + PBIR 2.0.0) Report.

Author: Bùi Nhất Phong (bnphongdata)
Design System: Finexy/Calescence Bento Grid + Pure #FFFFFF Cards on #E9EDF4 + Clear Drop Shadows + Periwinkle/Indigo Accent
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PBI_ROOT = PROJECT_ROOT / "bi" / "powerbi_project"
SM_DIR = PBI_ROOT / "CreditCardFraud.SemanticModel"
TMDL_TABLES_DIR = SM_DIR / "definition" / "tables"
REPORT_DIR = PBI_ROOT / "CreditCardFraud.Report"
DEF_DIR = REPORT_DIR / "definition"
PAGES_DIR = DEF_DIR / "pages"
RES_DIR = REPORT_DIR / "StaticResources" / "RegisteredResources"

SCHEMA_PBIP = "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json"
SCHEMA_PBISM = "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"

# Calm 2-Tone Cohesive Palette (Indigo-Blue + Soft Periwinkle on Neutral Mist)
CANVAS_BG = "#E9EDF4"
CARD_WHITE = "#FFFFFF"
INK_DARK = "#18181B"
INK_MUTED = "#71717A"
ACCENT_BLUE = "#4F6BED"
SOFT_BLUE = "#93B4F8"
ALERT_CORAL = "#EF5350"
BORDER_SUBTLE = "#E4E8F0"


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


def _visible_shadow() -> list[dict]:
    return [
        {
            "properties": {
                "show": _lit("true"),
                "color": {"solid": {"color": _lit("'#475569'")}},
                "position": _lit("'Outer'"),
                "preset": _lit("'Custom'"),
                "angle": _lit("45D"),
                "shadowBlur": _lit("22D"),
                "shadowSpread": _lit("2D"),
                "shadowDistance": _lit("8D"),
                "transparency": _lit("65D"),
            }
        }
    ]


def _bento_container(
    title: str,
    subtitle: str | None = None,
    bg_hex: str = CARD_WHITE,
    border_hex: str = BORDER_SUBTLE,
    title_hex: str = INK_DARK,
    subtitle_hex: str = INK_MUTED,
    radius: int = 18,
    show_title: bool = True,
) -> dict:
    objs: dict = {
        "title": [
            {
                "properties": {
                    "show": _lit("true" if show_title else "false"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": {"solid": {"color": _lit(f"'{title_hex}'")}},
                    "fontSize": _lit("10.5D"),
                    "fontFamily": _lit("'Segoe UI Semibold'"),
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
                    "color": {"solid": {"color": _lit(f"'{border_hex}'")}},
                    "radius": _lit(f"{radius}D"),
                }
            }
        ],
        "dropShadow": _visible_shadow(),
    }
    if subtitle:
        objs["subTitle"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{subtitle}'"),
                    "fontColor": {"solid": {"color": _lit(f"'{subtitle_hex}'")}},
                    "fontSize": _lit("8.5D"),
                    "fontFamily": _lit("'Segoe UI'"),
                }
            }
        ]
    return objs


def _make_canvas_greeting(
    vid: str, x: int, y: int, w: int, h: int, z: int, headline: str, subline: str
) -> dict:
    """Floating greeting text directly on the #E9EDF4 canvas (Finexy / Influency style)."""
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
                                                "fontSize": "16pt",
                                                "fontFamily": "Segoe UI Semibold",
                                                "color": "#18181B",
                                            },
                                        }
                                    ]
                                },
                                {
                                    "textRuns": [
                                        {
                                            "value": subline,
                                            "textStyle": {
                                                "fontSize": "9.5pt",
                                                "fontFamily": "Segoe UI",
                                                "color": "#71717A",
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
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "dropShadow": [{"properties": {"show": _lit("false")}}],
            },
        },
    }


def _make_top_pill_brand(
    vid: str, x: int, y: int, w: int, h: int, z: int, label: str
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
                                            "value": label,
                                            "textStyle": {
                                                "fontWeight": "bold",
                                                "fontSize": "11pt",
                                                "fontFamily": "Segoe UI Semibold",
                                                "color": "#18181B",
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
            "visualContainerObjects": _bento_container(
                "", bg_hex=CARD_WHITE, border_hex=BORDER_SUBTLE, radius=24, show_title=False
            ),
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
                "items": [
                    {
                        "properties": {
                            "fontColor": {"solid": {"color": _lit("'#18181B'")}},
                            "fontFamily": _lit("'Segoe UI'"),
                        }
                    }
                ],
            },
            "visualContainerObjects": _bento_container(title, radius=20),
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
    is_hero: bool = False,
    val_size: int = 22,
) -> dict:
    bg_hex = ACCENT_BLUE if is_hero else CARD_WHITE
    border_hex = ACCENT_BLUE if is_hero else BORDER_SUBTLE
    title_hex = "#E0E7FF" if is_hero else INK_MUTED
    sub_hex = "#C7D2FE" if is_hero else INK_MUTED
    val_hex = "#FFFFFF" if is_hero else INK_DARK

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
                            "color": {"solid": {"color": _lit(f"'{val_hex}'")}},
                            "fontSize": _lit(f"{val_size}D"),
                            "fontFamily": _lit("'Segoe UI Semibold'"),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _bento_container(
                title,
                subtitle,
                bg_hex=bg_hex,
                border_hex=border_hex,
                title_hex=title_hex,
                subtitle_hex=sub_hex,
                radius=18,
            ),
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
    bar_hex: str = ACCENT_BLUE,
    y_display_name: str | None = None,
) -> dict:
    objs: dict = {
        "dataPoint": [
            {"properties": {"fill": {"solid": {"color": _lit(f"'{bar_hex}'")}}}}
        ],
        "labels": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#3F3F46'")}},
                    "fontSize": _lit("8.5D"),
                }
            }
        ],
        "legend": [{"properties": {"show": _lit("false")}}],
        "categoryAxis": [
            {
                "properties": {
                    "showAxisTitle": _lit("false"),
                    "labelColor": {"solid": {"color": _lit("'#71717A'")}},
                    "gridlineShow": _lit("false"),
                }
            }
        ],
        "valueAxis": [
            {
                "properties": {
                    "showAxisTitle": _lit("false"),
                    "labelColor": {"solid": {"color": _lit("'#71717A'")}},
                    "gridlineShow": _lit("true"),
                    "gridlineColor": {"solid": {"color": _lit("'#E4E8F0'")}},
                    "gridlineStyle": _lit("'dashed'"),
                }
            }
        ],
    }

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
                        "projections": [
                            _proj(_msr_field(y_entity, y_msr), f"{y_entity}.{y_msr}", y_display_name)
                        ]
                    },
                }
            },
            "objects": objs,
            "visualContainerObjects": _bento_container(title, subtitle, radius=18),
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
            "objects": {
                "columnHeaders": [
                    {
                        "properties": {
                            "fontColor": {"solid": {"color": _lit("'#18181B'")}},
                            "backColor": {"solid": {"color": _lit("'#F4F6FA'")}},
                            "fontFamily": _lit("'Segoe UI Semibold'"),
                        }
                    }
                ],
                "values": [
                    {
                        "properties": {
                            "fontColorPrimary": {"solid": {"color": _lit("'#18181B'")}},
                            "backColorPrimary": {"solid": {"color": _lit("'#FFFFFF'")}},
                            "backColorSecondary": {"solid": {"color": _lit("'#F9FAFC'")}},
                        }
                    }
                ],
                "grid": [
                    {
                        "properties": {
                            "gridVertical": _lit("false"),
                            "gridHorizontal": _lit("true"),
                            "gridHorizontalColor": {"solid": {"color": _lit("'#ECEFF5'")}},
                        }
                    }
                ],
            },
            "visualContainerObjects": _bento_container(title, subtitle, radius=18),
        },
    }


def build_pbi_report() -> list[Path]:
    """Generate Asymmetric Bento .pbip, .pbism, .pbir, Theme & 3 Vietnamese pages."""
    if PAGES_DIR.exists():
        shutil.rmtree(PAGES_DIR)
    written: list[Path] = []

    # 1. Top-level .pbip, .pbism, .pbir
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

    # 2. Clean 2-Tone Bento Theme JSON (#E9EDF4 canvas, pure #FFFFFF cards, strong visible shadow)
    theme_path = RES_DIR / "ExecutiveTheme.json"
    _write_json(
        theme_path,
        {
            "name": "BentoCleanBlueVI",
            "dataColors": [
                ACCENT_BLUE,
                SOFT_BLUE,
                INK_DARK,
                ALERT_CORAL,
                "#10B981",
                "#A1A1AA",
                "#6366F1",
                "#CBD5E1",
            ],
            "background": CANVAS_BG,
            "foreground": INK_DARK,
            "tableAccent": ACCENT_BLUE,
            "good": "#10B981",
            "neutral": "#F59E0B",
            "bad": ALERT_CORAL,
            "textClasses": {
                "title": {"fontFace": "Segoe UI Semibold", "color": INK_DARK, "fontSize": 10.5},
                "header": {"fontFace": "Segoe UI Semibold", "color": INK_DARK, "fontSize": 10.5},
                "label": {"fontFace": "Segoe UI", "color": INK_MUTED, "fontSize": 9},
                "callout": {"fontFace": "Segoe UI Semibold", "color": INK_DARK, "fontSize": 22},
            },
            "visualStyles": {
                "*": {
                    "*": {
                        "background": [
                            {"color": {"solid": {"color": CARD_WHITE}}, "transparency": 0}
                        ],
                        "border": [
                            {
                                "show": True,
                                "color": {"solid": {"color": BORDER_SUBTLE}},
                                "radius": 18,
                            }
                        ],
                        "dropShadow": [
                            {
                                "show": True,
                                "color": {"solid": {"color": "#475569"}},
                                "preset": "Custom",
                                "position": "Outer",
                                "angle": 45,
                                "shadowBlur": 22,
                                "shadowSpread": 2,
                                "shadowDistance": 8,
                                "transparency": 65,
                            }
                        ],
                    }
                }
            },
        },
    )
    written.append(theme_path)

    # Remove old SoftMeshBackdrop.svg if present so canvas stays clean #E9EDF4
    old_svg = RES_DIR / "SoftMeshBackdrop.svg"
    if old_svg.exists():
        old_svg.unlink()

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
        ("TongQuanDieuHanh", "1. Tổng Quan"),
        ("PhanTichNguyenNhan", "2. Phân Tích & ML"),
        ("BangDiemVaChiTiet", "3. Chi Tiết"),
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
                                "color": {"solid": {"color": _lit(f"'{CANVAS_BG}'")}},
                                "transparency": _lit("0D"),
                            }
                        }
                    ]
                },
            },
        )
        written.append(p_path)

    # ================= PAGE 1: ASYMMETRIC FINEXY-STYLE BENTO GRID =================
    p1_visuals = [
        # Top pill bar + 3 pill slicers
        _make_top_pill_brand("p1_brand", 20, 16, 684, 52, 0, "🛡️ FraudGuard BI  •  Phân Tích Thẻ Tín Dụng"),
        _make_slicer("p1_slicer_day", 720, 16, 172, 52, 1, "dim_date", "day_label_vi", "Ngày"),
        _make_slicer("p1_slicer_win", 904, 16, 172, 52, 2, "dim_time_bucket", "time_window_vi", "Khung giờ"),
        _make_slicer("p1_slicer_tier", 1088, 16, 172, 52, 3, "dim_amount_tier", "tier_label_vi", "Mức tiền"),
        # Clean floating greeting directly on canvas (Finexy / Influency style)
        _make_canvas_greeting(
            "p1_greeting",
            22,
            76,
            1236,
            50,
            4,
            "Xin chào, Bùi Nhất Phong — Tổng Quan Rủi Ro Thẻ",
            "284.807 giao dịch (€25,16M) • Kiểm thử độc lập Ngày 2: ngưỡng ML τ* = 0,95 tiết kiệm ròng €13.832",
        ),
        # Left Column Top: Tall Balance Card
        _make_card(
            "p1_ban_vol",
            20,
            134,
            344,
            220,
            5,
            "fact_transactions",
            "Tổng Giá Trị (EUR)",
            "Tổng giá trị giao dịch (48h)",
            "284.807 giao dịch • Trung vị €22,00",
            is_hero=False,
            val_size=26,
        ),
        # Center Column: 2x2 Bento KPI Matrix (Finexy style: 1 Hero Blue + 3 Crisp White)
        _make_card(
            "p1_ban_sav",
            380,
            134,
            212,
            102,
            6,
            "mart_cfo_threshold_curve",
            "Lợi Ích Ròng Tối Đa (EUR)",
            "Tiết kiệm ròng ML",
            "τ* = 0,95 | Chính xác 81,3%",
            is_hero=True,
            val_size=19,
        ),
        _make_card(
            "p1_ban_exp",
            608,
            134,
            212,
            102,
            7,
            "fact_transactions",
            "Phơi Nhiễm Gian Lận (EUR)",
            "Tổng tiền gian lận",
            "492 vụ | 20% vụ = 82% tiền",
            is_hero=False,
            val_size=19,
        ),
        _make_card(
            "p1_ban_rate",
            380,
            252,
            212,
            102,
            8,
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Tỷ lệ gian lận chung",
            "Đêm 48,2 vs Ngày 13,8 bps",
            is_hero=False,
            val_size=19,
        ),
        _make_card(
            "p1_ban_cnt",
            608,
            252,
            212,
            102,
            9,
            "fact_transactions",
            "Số Vụ Gian Lận",
            "Số giao dịch gian lận",
            "Lệnh €0,00 rủi ro gấp 8,7×",
            is_hero=False,
            val_size=19,
        ),
        # Right Column Top: Tier Rate Chart
        _make_chart(
            "p1_chart_tier_rate",
            "clusteredBarChart",
            836,
            134,
            424,
            220,
            10,
            "dim_amount_tier",
            "tier_label_vi",
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Tỷ lệ gian lận theo mức tiền (bps)",
            "Lệnh €0,00 cao nhất (138,3 bps)",
            bar_hex=ACCENT_BLUE,
        ),
        # Left Column Bottom: Time Window Breakdown
        _make_chart(
            "p1_chart_win",
            "clusteredBarChart",
            20,
            370,
            344,
            330,
            11,
            "dim_time_bucket",
            "time_window_vi",
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Rủi ro theo khung giờ (bps)",
            "Ban đêm (00–05) gấp 3,5× ban ngày",
            bar_hex=SOFT_BLUE,
        ),
        # Bottom-Right Wide Card: 48h Trend Line Chart
        _make_chart(
            "p1_chart_hourly",
            "lineChart",
            380,
            370,
            880,
            330,
            12,
            "dim_time_bucket",
            "hour_index",
            "fact_transactions",
            "Tỷ Lệ Gian Lận (bps)",
            "Diễn biến tỷ lệ gian lận qua 48 giờ (Giờ 0–47)",
            "Đỉnh bất thường tại Giờ 2 (133 bps) & Giờ 26 (205 bps) | Mức nền = 17,27 bps",
            bar_hex=ACCENT_BLUE,
        ),
    ]
    for v in p1_visuals:
        vp = PAGES_DIR / "TongQuanDieuHanh" / "visuals" / v["name"] / "visual.json"
        _write_json(vp, v)
        written.append(vp)

    # ================= PAGE 2: NGUYÊN NHÂN & MÔ HÌNH ML =================
    p2_visuals = [
        _make_top_pill_brand("p2_brand", 20, 16, 684, 52, 0, "🛡️ FraudGuard BI  •  Nguyên Nhân & Mô Hình ML"),
        _make_slicer("p2_slicer_day", 720, 16, 172, 52, 1, "dim_date", "day_label_vi", "Ngày"),
        _make_slicer("p2_slicer_tier", 904, 16, 172, 52, 2, "dim_amount_tier", "tier_label_vi", "Mức tiền"),
        _make_slicer("p2_slicer_dup", 1088, 16, 172, 52, 3, "fact_transactions", "dup_status_vi", "Trùng lặp"),
        _make_canvas_greeting(
            "p2_greeting",
            22,
            76,
            1236,
            50,
            4,
            "Đặc Trưng Phân Biệt & Tối Ưu Ngưỡng Cảnh Báo",
            "Kiểm định Mann-Whitney + BH-FDR (27/30 biến đạt q < 0,05) và kiểm thử Out-of-Time Ngày 2",
        ),
        _make_chart(
            "p2_chart_pca",
            "clusteredBarChart",
            20,
            134,
            612,
            274,
            5,
            "mart_pca_effect_sizes",
            "feature_name",
            "mart_pca_effect_sizes",
            "Độ Lớn Cliff Delta",
            "Top 10 biến phân tách mạnh nhất (|Cliff's δ|)",
            "PCA L2 Norm, V14, V4, V12 & V11 đạt mức > 0,80",
            bar_hex=ACCENT_BLUE,
        ),
        _make_chart(
            "p2_chart_kitagawa",
            "clusteredColumnChart",
            648,
            134,
            612,
            274,
            6,
            "mart_kitagawa_decomposition",
            "step_label_vi",
            "mart_kitagawa_decomposition",
            "Giá Trị Kitagawa (bps)",
            "Phân rã Kitagawa: Ngày 1 → Ngày 2 (-4,45 bps)",
            "Giảm thực chất -4,39 bps | Lệch cơ cấu chỉ -0,06 bps",
            bar_hex=INK_DARK,
        ),
        _make_chart(
            "p2_chart_cfo_net",
            "lineChart",
            20,
            424,
            612,
            276,
            7,
            "mart_cfo_threshold_curve",
            "threshold",
            "mart_cfo_threshold_curve",
            "Lợi Ích Ròng CFO (EUR)",
            "Tiết kiệm ròng theo ngưỡng τ (Đỉnh tại τ* = 0,95: €13.832)",
            "Tiết kiệm ròng = Tiền chặn được - (€5 × Cảnh báo) - (€2,5 × Báo nhầm)",
            bar_hex=ACCENT_BLUE,
        ),
        _make_chart(
            "p2_chart_cfo_prev",
            "lineChart",
            648,
            424,
            612,
            276,
            8,
            "mart_cfo_threshold_curve",
            "threshold",
            "mart_cfo_threshold_curve",
            "Gian Lận Chặn Được (EUR)",
            "Tổng tiền gian lận chặn được theo ngưỡng τ (Ngày 2: €26.122)",
            "Ngưỡng quá thấp đẩy chi phí rà soát vượt tiền cứu được",
            bar_hex=SOFT_BLUE,
        ),
    ]
    for v in p2_visuals:
        vp = PAGES_DIR / "PhanTichNguyenNhan" / "visuals" / v["name"] / "visual.json"
        _write_json(vp, v)
        written.append(vp)

    # ================= PAGE 3: CHI TIẾT & BẢNG ĐIỂM =================
    p3_visuals = [
        _make_top_pill_brand("p3_brand", 20, 16, 684, 52, 0, "🛡️ FraudGuard BI  •  Bảng Điểm Chi Tiết"),
        _make_slicer("p3_slicer_day", 720, 16, 172, 52, 1, "dim_date", "day_label_vi", "Ngày"),
        _make_slicer("p3_slicer_win", 904, 16, 172, 52, 2, "dim_time_bucket", "time_window_vi", "Khung giờ"),
        _make_slicer("p3_slicer_dup", 1088, 16, 172, 52, 3, "fact_transactions", "dup_status_vi", "Trùng lặp"),
        _make_canvas_greeting(
            "p3_greeting",
            22,
            76,
            1236,
            50,
            4,
            "Bảng Tổng Hợp Theo Mức Tiền & Khoảng Tin Cậy Wilson 95%",
            "Tra cứu chi tiết số giao dịch, số vụ gian lận, tiền bị mất và cảnh báo cỡ mẫu nhỏ (n < 30)",
        ),
        _make_chart(
            "p3_chart_tier_eur",
            "clusteredBarChart",
            20,
            134,
            612,
            230,
            5,
            "dim_amount_tier",
            "tier_label_vi",
            "fact_transactions",
            "Phơi Nhiễm Gian Lận (EUR)",
            "Tổng tiền gian lận theo mức giá trị (EUR)",
            "Giao dịch > €250 chiếm 74% tổng tiền mất",
            bar_hex=ACCENT_BLUE,
            y_display_name="Tiền bị gian lận (EUR)",
        ),
        _make_chart(
            "p3_chart_cnt",
            "clusteredBarChart",
            648,
            134,
            612,
            230,
            6,
            "dim_amount_tier",
            "tier_label_vi",
            "fact_transactions",
            "Số Vụ Gian Lận",
            "Số vụ gian lận theo mức giá trị",
            "Kiểm tra điều kiện tối thiểu n >= 30 khi so sánh tỷ lệ",
            bar_hex=SOFT_BLUE,
        ),
        _make_table(
            "p3_table_scorecard",
            20,
            380,
            1240,
            320,
            7,
            "Bảng chi tiết theo mức tiền giao dịch",
            "Tác giả: Bùi Nhất Phong (bnphongdata)",
            [
                ("dim_amount_tier", "tier_label_vi", False, "Mức giá trị"),
                ("fact_transactions", "Tổng Giao Dịch", True, "Số giao dịch"),
                ("fact_transactions", "Số Vụ Gian Lận", True, "Số vụ gian lận"),
                ("fact_transactions", "Phơi Nhiễm Gian Lận (EUR)", True, "Tiền bị gian lận (EUR)"),
                ("fact_transactions", "Tỷ Trọng Phơi Nhiễm %", True, "% Tổng thiệt hại"),
                ("fact_transactions", "Tỷ Lệ Gian Lận (bps)", True, "Tỷ lệ (bps)"),
                ("fact_transactions", "Wilson CI Hạ (bps)", True, "Wilson Hạ (bps)"),
                ("fact_transactions", "Wilson CI Thượng (bps)", True, "Wilson Thượng (bps)"),
                ("fact_transactions", "Chênh Lệch So Với Nền (bps)", True, "Δ So với nền"),
                ("fact_transactions", "Cảnh Báo Mẫu Nhỏ", True, "Độ tin cậy mẫu"),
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
                tmdl_measures[tbl].add(m_msr.group(1).strip().replace("''", "'"))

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
    print(f"Generated {len(files)} PBIR/PBIP/Resource files.")
    res = validate_pbir_and_tmdl()
    print(json.dumps(res, indent=2))
