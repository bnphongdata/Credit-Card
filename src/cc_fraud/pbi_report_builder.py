"""Build Vietnamese 3-Page Bento-Glassmorphism Power BI (.pbip + PBIR 2.0.0) Report.

Author: Bùi Nhất Phong (bnphongdata)
Design System: Midnight Slate & Soft Coral + Bento 16px Rounding + Glassmorphism + Diffused Shadows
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
RES_DIR = REPORT_DIR / "StaticResources" / "RegisteredResources"

SCHEMA_PBIP = "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json"
SCHEMA_PBISM = "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"

# Midnight Slate & Soft Coral Palette (Calm, Eye-Friendly)
SLATE_NAVY = "#2C4059"
OCEAN_TEAL = "#2D767F"
SOFT_CORAL = "#EA5455"
WARM_APRICOT = "#EF7B3E"
MINT_TEAL = "#49BEB6"
STEEL_BLUE = "#4A89AC"
TEXT_INK = "#0F172A"
TEXT_MUTED = "#64748B"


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


def _bento_container(
    title: str,
    subtitle: str | None = None,
    bg_hex: str = "#FFFFFF",
    bg_transparency: int = 8,
    border_hex: str = "#FFFFFF",
    title_hex: str = TEXT_INK,
    subtitle_hex: str = TEXT_MUTED,
) -> dict:
    objs: dict = {
        "title": [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": {"solid": {"color": _lit(f"'{title_hex}'")}},
                    "fontSize": _lit("11D"),
                    "fontFamily": _lit("'Segoe UI Semibold'"),
                }
            }
        ],
        "background": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{bg_hex}'")}},
                    "transparency": _lit(f"{bg_transparency}D"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{border_hex}'")}},
                    "radius": _lit("16D"),
                }
            }
        ],
        "dropShadow": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#0F172A'")}},
                    "position": _lit("'Outer'"),
                    "preset": _lit("'Custom'"),
                    "shadowBlur": _lit("18D"),
                    "shadowSpread": _lit("0D"),
                    "shadowDistance": _lit("4D"),
                    "transparency": _lit("90D"),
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
                    "fontColor": {"solid": {"color": _lit(f"'{subtitle_hex}'")}},
                    "fontSize": _lit("9D"),
                    "fontFamily": _lit("'Segoe UI'"),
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
                                                "fontSize": "13pt",
                                                "fontFamily": "Segoe UI Semibold",
                                                "color": "#0F172A",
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
                                                "color": "#64748B",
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
                            "color": {"solid": {"color": _lit("'#FFFFFF'")}},
                            "transparency": _lit("10D"),
                        }
                    }
                ],
                "border": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "color": {"solid": {"color": _lit("'#FFFFFF'")}},
                            "radius": _lit("16D"),
                        }
                    }
                ],
                "dropShadow": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "color": {"solid": {"color": _lit("'#0F172A'")}},
                            "position": _lit("'Outer'"),
                            "preset": _lit("'Custom'"),
                            "shadowBlur": _lit("18D"),
                            "shadowSpread": _lit("0D"),
                            "shadowDistance": _lit("4D"),
                            "transparency": _lit("90D"),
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
                "items": [
                    {
                        "properties": {
                            "fontColor": {"solid": {"color": _lit("'#1E293B'")}},
                            "fontFamily": _lit("'Segoe UI'"),
                        }
                    }
                ],
            },
            "visualContainerObjects": _bento_container(title, bg_transparency=10),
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
    accent_hex: str = SLATE_NAVY,
) -> dict:
    bg_hex = OCEAN_TEAL if is_hero else "#FFFFFF"
    bg_trans = 0 if is_hero else 8
    border_hex = OCEAN_TEAL if is_hero else "#FFFFFF"
    title_hex = "#E2E8F0" if is_hero else TEXT_MUTED
    sub_hex = "#CCFBF1" if is_hero else TEXT_MUTED
    val_hex = "#FFFFFF" if is_hero else accent_hex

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
                            "fontSize": _lit("23D"),
                            "fontFamily": _lit("'DIN'"),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _bento_container(
                title,
                subtitle,
                bg_hex=bg_hex,
                bg_transparency=bg_trans,
                border_hex=border_hex,
                title_hex=title_hex,
                subtitle_hex=sub_hex,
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
    bar_hex: str = STEEL_BLUE,
    y_display_name: str | None = None,
) -> dict:
    axis_color = _lit("'#64748B'")
    grid_color = _lit("'#E2E8F0'")
    objs: dict = {
        "dataPoint": [
            {"properties": {"fill": {"solid": {"color": _lit(f"'{bar_hex}'")}}}}
        ],
        "labels": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#334155'")}},
                    "fontSize": _lit("9D"),
                }
            }
        ],
        "legend": [{"properties": {"show": _lit("false")}}],
        "categoryAxis": [
            {
                "properties": {
                    "showAxisTitle": _lit("false"),
                    "labelColor": {"solid": {"color": axis_color}},
                    "gridlineShow": _lit("false"),
                }
            }
        ],
        "valueAxis": [
            {
                "properties": {
                    "showAxisTitle": _lit("false"),
                    "labelColor": {"solid": {"color": axis_color}},
                    "gridlineShow": _lit("true"),
                    "gridlineColor": {"solid": {"color": grid_color}},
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
            "visualContainerObjects": _bento_container(title, subtitle),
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
                            "fontColor": {"solid": {"color": _lit("'#1E293B'")}},
                            "backColor": {"solid": {"color": _lit("'#F1F5F9'")}},
                            "fontFamily": _lit("'Segoe UI Semibold'"),
                        }
                    }
                ],
                "values": [
                    {
                        "properties": {
                            "fontColorPrimary": {"solid": {"color": _lit("'#1E293B'")}},
                            "backColorPrimary": {"solid": {"color": _lit("'#FFFFFF'")}},
                            "backColorSecondary": {"solid": {"color": _lit("'#F8FAFC'")}},
                        }
                    }
                ],
                "grid": [
                    {
                        "properties": {
                            "gridVertical": _lit("false"),
                            "gridHorizontal": _lit("true"),
                            "gridHorizontalColor": {"solid": {"color": _lit("'#E2E8F0'")}},
                        }
                    }
                ],
            },
            "visualContainerObjects": _bento_container(title, subtitle),
        },
    }


def build_pbi_report() -> list[Path]:
    """Generate Bento-Glassmorphism .pbip, .pbism, .pbir, Theme, SVG Mesh & 3 VI pages."""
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

    # 2. Soft Glassmorphism Theme JSON (Midnight Slate & Soft Coral + Bento 16px + Diffused Shadow)
    theme_path = RES_DIR / "ExecutiveTheme.json"
    _write_json(
        theme_path,
        {
            "name": "BentoGlassCalmVI",
            "dataColors": [
                SLATE_NAVY,
                OCEAN_TEAL,
                SOFT_CORAL,
                WARM_APRICOT,
                MINT_TEAL,
                "#FFD461",
                STEEL_BLUE,
                TEXT_MUTED,
            ],
            "background": "#EEF2F6",
            "foreground": "#1E293B",
            "tableAccent": OCEAN_TEAL,
            "good": MINT_TEAL,
            "neutral": WARM_APRICOT,
            "bad": SOFT_CORAL,
            "textClasses": {
                "title": {"fontFace": "Segoe UI Semibold", "color": "#0F172A", "fontSize": 11},
                "header": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 11},
                "label": {"fontFace": "Segoe UI", "color": "#64748B", "fontSize": 9.5},
                "callout": {"fontFace": "DIN", "color": "#0F172A", "fontSize": 23},
            },
            "visualStyles": {
                "*": {
                    "*": {
                        "background": [
                            {"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 8}
                        ],
                        "border": [
                            {
                                "show": True,
                                "color": {"solid": {"color": "#FFFFFF"}},
                                "radius": 16,
                            }
                        ],
                        "dropShadow": [
                            {
                                "show": True,
                                "color": {"solid": {"color": "#0F172A"}},
                                "preset": "Custom",
                                "position": "Outer",
                                "shadowBlur": 18,
                                "shadowSpread": 0,
                                "shadowDistance": 4,
                                "transparency": 90,
                            }
                        ],
                    }
                }
            },
        },
    )
    written.append(theme_path)

    # 3. Soft Pastel Gradient Mesh Backdrop SVG (powers translucent glassmorphism cards)
    RES_DIR.mkdir(parents=True, exist_ok=True)
    mesh_svg = RES_DIR / "SoftMeshBackdrop.svg"
    mesh_svg.write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
  <defs>
    <radialGradient id="g1" cx="15%" cy="15%" r="55%">
      <stop offset="0%" stop-color="#D8EEFA" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#EEF2F6" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g2" cx="88%" cy="22%" r="50%">
      <stop offset="0%" stop-color="#E0F7F4" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#EEF2F6" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g3" cx="65%" cy="88%" r="55%">
      <stop offset="0%" stop-color="#FDECE8" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#EEF2F6" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1280" height="720" fill="#EEF2F6"/>
  <rect width="1280" height="720" fill="url(#g1)"/>
  <rect width="1280" height="720" fill="url(#g2)"/>
  <rect width="1280" height="720" fill="url(#g3)"/>
</svg>
""",
        encoding="utf-8",
    )
    written.append(mesh_svg)

    # 4. Report metadata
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
                        },
                        {
                            "name": "SoftMeshBackdrop.svg",
                            "path": "SoftMeshBackdrop.svg",
                            "type": "Image",
                        },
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

    # Page definitions with soft gradient mesh background image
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
                                "color": {"solid": {"color": _lit("'#EEF2F6'")}},
                                "transparency": _lit("0D"),
                                "image": {
                                    "image": {
                                        "name": _lit("'SoftMeshBackdrop.svg'"),
                                        "url": {
                                            "expr": {
                                                "ResourcePackageItem": {
                                                    "PackageName": "RegisteredResources",
                                                    "PackageType": 1,
                                                    "ItemName": "SoftMeshBackdrop.svg",
                                                }
                                            }
                                        },
                                        "scaling": _lit("'Fill'"),
                                    }
                                },
                            }
                        }
                    ]
                },
            },
        )
        written.append(p_path)

    # ================= PAGE 1: TỔNG QUAN ĐIỀU HÀNH =================
    p1_visuals = [
        _make_textbox(
            "p1_header",
            16,
            16,
            696,
            64,
            0,
            "Giám Sát Rủi Ro Gian Lận Thẻ Tín Dụng",
            "284.807 giao dịch (€25,16M) ghi nhận €60.128 thiệt hại; lệnh €0,00 rủi ro gấp 8,7× và ngưỡng ML τ*=0,95 giúp tiết kiệm ròng €13.832.",
        ),
        _make_slicer("p1_slicer_day", 728, 16, 168, 64, 1, "dim_date", "day_label_vi", "Ngày giao dịch"),
        _make_slicer("p1_slicer_win", 908, 16, 172, 64, 2, "dim_time_bucket", "time_window_vi", "Khung giờ"),
        _make_slicer("p1_slicer_tier", 1092, 16, 172, 64, 3, "dim_amount_tier", "tier_label_vi", "Mức tiền"),
        _make_card(
            "p1_ban_vol",
            16,
            96,
            300,
            104,
            4,
            "fact_transactions",
            "Tổng Giá Trị (EUR)",
            "Tổng giá trị giao dịch (48h)",
            "284.807 GD | Trung vị €22,00",
            is_hero=False,
            accent_hex=SLATE_NAVY,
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
            "Tổng tiền bị gian lận",
            "492 vụ | 20% vụ lớn chiếm 82,0% tiền mất",
            is_hero=False,
            accent_hex=SOFT_CORAL,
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
            "Tỷ lệ gian lận (bps = 0,01%)",
            "Thử thẻ €0,00: 138,3 bps | Ban đêm: 48,2 bps",
            is_hero=False,
            accent_hex=WARM_APRICOT,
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
            "Tiết kiệm ròng Ngày 2 (τ* = 0,95)",
            "182 cảnh báo | Chính xác 81,3% | Bắt 73,6%",
            is_hero=True,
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
            "Lệnh thử thẻ €0,00 có tỷ lệ gian lận cao nhất (138,3 bps)",
            "Cao gấp 8,7× giao dịch có trả tiền | Nhóm €0,00 (n=25) & > €1.000 (n=9) cần xem Wilson CI",
            bar_hex=SOFT_CORAL,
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
            "Giao dịch trên €250 chiếm tới 74% tổng tiền bị mất",
            "Tổng tiền gian lận (EUR) tập trung ở nhóm Lớn (€250–€1.000) và Giá trị cao (> €1.000)",
            bar_hex=STEEL_BLUE,
            y_display_name="Tiền bị gian lận (EUR)",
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
            "Khung giờ đêm (00:00–05:59) rủi ro gấp 3,5× ban ngày, đỉnh tại Giờ 2 & Giờ 26",
            "Diễn biến 48 giờ liên tục (0–23: Ngày 1, 24–47: Ngày 2) | Mức trung bình danh mục = 17,27 bps",
            bar_hex=OCEAN_TEAL,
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
            "Đặc Trưng Phân Biệt Gian Lận & Tối Ưu Ngưỡng Cảnh Báo",
            "Kiểm định Mann-Whitney + BH-FDR (27/30 tín hiệu đạt q < 0,05) và kiểm thử độc lập Ngày 2.",
        ),
        _make_slicer("p2_slicer_day", 728, 16, 168, 64, 1, "dim_date", "day_label_vi", "Ngày giao dịch"),
        _make_slicer("p2_slicer_tier", 908, 16, 172, 64, 2, "dim_amount_tier", "tier_label_vi", "Mức tiền"),
        _make_slicer("p2_slicer_dup", 1092, 16, 172, 64, 3, "fact_transactions", "dup_status_vi", "Trạng thái trùng"),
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
            "PCA L2 Norm, V14, V4, V12 & V11 phân tách rõ nhất (|δ| > 0,80)",
            "Top 10 biến phân biệt giao dịch gian lận và hợp lệ sau hiệu chỉnh BH-FDR",
            bar_hex=STEEL_BLUE,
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
            "Ngày 2 giảm -4,45 bps do tỷ lệ gian lận giảm thật (-4,39 bps)",
            "Phân rã Kitagawa: thay đổi cơ cấu mức tiền chỉ tác động -0,06 bps",
            bar_hex=SLATE_NAVY,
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
            "Ngưỡng τ* = 0,95 giúp tiết kiệm ròng cao nhất (€13.832)",
            "Tiết kiệm ròng = Tiền chặn được - (€5,00 × Cảnh báo) - (€2,50 × Báo nhầm)",
            bar_hex=OCEAN_TEAL,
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
            "Tổng tiền gian lận chặn được theo ngưỡng τ (Ngày 2: €26.122)",
            "Hạ ngưỡng quá thấp sẽ làm chi phí rà soát và báo nhầm vượt tiền chặn được",
            bar_hex=SOFT_CORAL,
        ),
    ]
    for v in p2_visuals:
        vp = PAGES_DIR / "PhanTichNguyenNhan" / "visuals" / v["name"] / "visual.json"
        _write_json(vp, v)
        written.append(vp)

    # ================= PAGE 3: BẢNG ĐIỂM & CHI TIẾT =================
    p3_visuals = [
        _make_textbox(
            "p3_header",
            16,
            16,
            696,
            64,
            0,
            "Bảng Thống Kê Chi Tiết Theo Mức Tiền & Khung Giờ",
            "Tra cứu theo ngày, khung giờ, trạng thái trùng lặp kèm khoảng tin cậy Wilson 95% và cảnh báo mẫu nhỏ.",
        ),
        _make_slicer("p3_slicer_day", 728, 16, 168, 64, 1, "dim_date", "day_label_vi", "Ngày giao dịch"),
        _make_slicer("p3_slicer_win", 908, 16, 172, 64, 2, "dim_time_bucket", "time_window_vi", "Khung giờ"),
        _make_slicer("p3_slicer_dup", 1092, 16, 172, 64, 3, "fact_transactions", "dup_status_vi", "Trạng thái trùng"),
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
            "Khung giờ đêm (00–05) đạt 48,2 bps — gấp 3,5× ban ngày",
            "Kiểm định Chi-Square p = 2,64e-35 | Cần siết quy tắc kiểm tra vào ca đêm",
            bar_hex=SOFT_CORAL,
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
            "Số vụ gian lận tập trung ở nhóm Vi mô (€0,01–€10) & Trung bình",
            "Kiểm tra điều kiện mẫu tối thiểu (n >= 30) khi so sánh tỷ lệ giữa các nhóm",
            bar_hex=SLATE_NAVY,
        ),
        _make_table(
            "p3_table_scorecard",
            16,
            376,
            1248,
            328,
            6,
            "Bảng tổng hợp rủi ro theo mức tiền (kèm Wilson 95% CI và độ tin cậy mẫu)",
            "Tác giả: Bùi Nhất Phong (bnphongdata) | Midnight Slate & Soft Coral Bento Theme",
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
