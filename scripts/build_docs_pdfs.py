#!/usr/bin/env python3
# Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
# Licensed under the terms in the repository LICENSE file.
"""
Generates three refined, card-framed monochrome Material 3 PDFs for Aven:

  1. docs/aven_Source_Code_Deposit.pdf        (public-safe; portal upload)
  2. docs/aven_Form_XIV_Draft.pdf             (local-only; contains contact info)
  3. docs/aven_College_Submission_Dossier.pdf (local-only; student submission packet)
"""

from __future__ import annotations

import json
import textwrap
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCS.mkdir(parents=True, exist_ok=True)

# Refined Monochrome Material 3 Palette (neutral zinc scale)
INK = colors.HexColor("#18181B")         # primary dark charcoal
TEXT = colors.HexColor("#27272A")        # body ink
MUTED = colors.HexColor("#52525B")       # secondary labels
LIGHT = colors.HexColor("#71717A")       # subtle metadata
BORDER = colors.HexColor("#D4D4D8")      # card outline
BORDER_SOFT = colors.HexColor("#E4E4E7") # inner hairlines
SURFACE = colors.HexColor("#F4F4F5")     # tonal container
SURFACE_ALT = colors.HexColor("#FAFAFA") # subtle zebra / soft card
BAR_BASE = colors.HexColor("#D4D4D8")    # baseline chart bar
WHITE = colors.white

CORE_SOURCE_FILES = [
    "src/lib/simulation/graph.ts",
    "src/lib/simulation/locks.ts",
    "src/lib/simulation/signals.ts",
    "src/lib/simulation/vehicles.ts",
    "src/lib/simulation/benchmark.ts",
    "src/lib/simulation/model/signalPredictor.ts",
    "src/lib/simulation/model/signalModelData.ts",
    "ml/train_signal_model.py",
]

TITLE = "Aven"
SUBTITLE = "Emergency Traffic Corridor & Transaction Locking Engine"
FULL_TITLE = "Aven — Emergency Traffic Corridor & Transaction Locking Engine"
ZEAL_NAME = "Zeal College of Engineering & Research, Pune"
ZEAL_DEPT = "Department of Artificial Intelligence & Machine Learning"
ZEAL_ADDRESS = "Zeal College of Engineering & Research, Survey No. 39, Narhe-Dhayari Rd, Narhe, Pune 411041"
PRIMARY_APPLICANT_ROLL = "TA30"
OWNER_NAME = "Ajinkya Ganesh Deore (TA30)"
COPYRIGHT = "Copyright (c) 2026-2027 Ajinkya Ganesh Deore"
TODAY = date.today().strftime("%d %B %Y")
MARGIN = 15 * mm
CONTENT_W = A4[0] - 2 * MARGIN  # 180 mm

AUTHORS_PUBLIC = [
    ("TA01", "Kartik Rajesh Adkar"),
    ("TA02", "Shivasai Shankar Ametwar"),
    ("TA22", "Divesh Ramesh Chawre"),
    ("TA28", "Pratik Maruti Dalvi"),
    ("TA30", "Ajinkya Ganesh Deore"),
    ("TA62", "Sarvesh Ramesh Jadhav"),
]


def load_private_authors() -> list[tuple[str, str, str, str]]:
    local_file = ROOT / "scripts" / "authors_private.local.json"
    if local_file.exists():
        rows = json.loads(local_file.read_text(encoding="utf-8"))
        cleaned = [
            (
                str(row[2]).strip(),
                str(row[1]).replace("*", "").strip(),
                str(row[3]).strip(),
                str(row[4]).strip(),
            )
            for row in rows
        ]
        return sorted(cleaned, key=lambda item: item[0])
    return [(roll, name, "", "") for roll, name in AUTHORS_PUBLIC]


AUTHORS_PRIVATE = load_private_authors()


def load_filing_record() -> dict[str, str]:
    local_file = ROOT / "scripts" / "filing_record.local.json"
    if local_file.exists():
        return json.loads(local_file.read_text(encoding="utf-8"))
    return {}


FILING = load_filing_record()

BENCHMARKS = [
    ("Mt Sinai W to NYU Langone", "3.39 km · ambulance", 108.7, 6, 15.7, 0, 85.6),
    ("Times Sq to Union Sq", "1.71 km · fire", 16.6, 1, 8.4, 0, 49.4),
    ("Chelsea Mkt to Grand Central", "3.33 km · police", 109.5, 6, 14.4, 0, 86.8),
]


def load_ml_report() -> dict:
    return json.loads((ROOT / "ml" / "evaluation_report.json").read_text(encoding="utf-8"))


def make_styles() -> dict[str, ParagraphStyle]:
    return {
        "eyebrow": ParagraphStyle(
            "eyebrow", fontName="Helvetica-Bold", fontSize=7.0, leading=9.5,
            textColor=colors.HexColor("#A1A1AA"), spaceAfter=3,
        ),
        "hero_title": ParagraphStyle(
            "hero_title", fontName="Helvetica-Bold", fontSize=24, leading=27,
            textColor=WHITE, spaceAfter=2,
        ),
        "hero_sub": ParagraphStyle(
            "hero_sub", fontName="Helvetica", fontSize=9.6, leading=13,
            textColor=colors.HexColor("#E4E4E7"),
        ),
        "hero_meta": ParagraphStyle(
            "hero_meta", fontName="Helvetica-Bold", fontSize=6.6, leading=9,
            textColor=colors.HexColor("#D4D4D8"),
        ),
        "sec": ParagraphStyle(
            "sec", fontName="Helvetica-Bold", fontSize=8.6, leading=11,
            textColor=INK, spaceAfter=0,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica", fontSize=8.4, leading=12.6,
            textColor=TEXT,
        ),
        "small": ParagraphStyle(
            "small", fontName="Helvetica", fontSize=7.4, leading=10.6,
            textColor=MUTED,
        ),
        "th": ParagraphStyle(
            "th", fontName="Helvetica-Bold", fontSize=6.8, leading=9,
            textColor=MUTED,
        ),
        "td": ParagraphStyle(
            "td", fontName="Helvetica", fontSize=7.8, leading=10.6,
            textColor=TEXT,
        ),
        "td_bold": ParagraphStyle(
            "td_bold", fontName="Helvetica-Bold", fontSize=7.8, leading=10.6,
            textColor=INK,
        ),
        "td_mono": ParagraphStyle(
            "td_mono", fontName="Courier", fontSize=7.0, leading=9.8,
            textColor=TEXT,
        ),
        "kpi_val": ParagraphStyle(
            "kpi_val", fontName="Helvetica-Bold", fontSize=14.0, leading=16.5,
            textColor=INK, alignment=0,
        ),
        "kpi_lbl": ParagraphStyle(
            "kpi_lbl", fontName="Helvetica", fontSize=6.9, leading=9.2,
            textColor=MUTED, alignment=0,
        ),
        "card_title": ParagraphStyle(
            "card_title", fontName="Helvetica-Bold", fontSize=8.0, leading=10.5,
            textColor=INK, spaceAfter=3,
        ),
        "card_body": ParagraphStyle(
            "card_body", fontName="Helvetica", fontSize=7.4, leading=10.8,
            textColor=MUTED,
        ),
    }


def make_chrome(doc_label: str, total_pages: int):
    def _draw(c: canvas.Canvas, doc: SimpleDocTemplate) -> None:
        c.saveState()
        w, h = A4
        if doc.page > 1:
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 8.0)
            c.drawString(MARGIN, h - 10.5 * mm, TITLE)
            c.setFillColor(LIGHT)
            c.setFont("Helvetica", 7.2)
            c.drawRightString(w - MARGIN, h - 10.5 * mm, doc_label)
            c.setStrokeColor(BORDER_SOFT)
            c.setLineWidth(0.55)
            c.line(MARGIN, h - 13 * mm, w - MARGIN, h - 13 * mm)

        c.setStrokeColor(BORDER_SOFT)
        c.setLineWidth(0.55)
        c.line(MARGIN, 12.5 * mm, w - MARGIN, 12.5 * mm)
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 6.8)
        c.drawString(MARGIN, 8.6 * mm, f"{COPYRIGHT}  ·  {TODAY}")
        c.drawRightString(w - MARGIN, 8.6 * mm, f"{doc.page} / {total_pages}")
        c.restoreState()

    return _draw


def hero_card(styles: dict[str, ParagraphStyle], eyebrow: str, title: str, subtitle: str, meta_line: str) -> Table:
    tbl = Table(
        [
            [Paragraph(escape(eyebrow.upper()), styles["eyebrow"])],
            [Paragraph(escape(title), styles["hero_title"])],
            [Paragraph(escape(subtitle), styles["hero_sub"])],
            [Paragraph(escape(meta_line), styles["hero_meta"])],
        ],
        colWidths=[CONTENT_W],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), INK),
        ("ROUNDEDCORNERS", [10, 10, 10, 10]),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (0, 0), 13),
        ("TOPPADDING", (0, 1), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (0, 2), 1),
        ("TOPPADDING", (0, 3), (0, 3), 7),
        ("BOTTOMPADDING", (0, 3), (0, 3), 12),
    ]))
    return tbl


def section_heading(styles: dict[str, ParagraphStyle], title: str, right_meta: str = "") -> Table:
    tbl = Table(
        [[
            Paragraph("", styles["sec"]),
            Paragraph(escape(title), styles["sec"]),
            Paragraph(escape(right_meta), ParagraphStyle(
                "sr", fontName="Helvetica", fontSize=7.0, leading=9.5,
                textColor=LIGHT, alignment=2,
            )),
        ]],
        colWidths=[3.5 * mm, 120 * mm, CONTENT_W - 123.5 * mm],
    )
    tbl.setStyle(TableStyle([
        ("LINEBEFORE", (0, 0), (0, 0), 2.4, INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("LEFTPADDING", (1, 0), (1, 0), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return tbl


def kpi_cards(styles: dict[str, ParagraphStyle], items: list[tuple[str, str]], val_size: float = 14.0) -> Table:
    val_style = styles["kpi_val"] if val_size == 14.0 else ParagraphStyle(
        f"kv_{val_size}", parent=styles["kpi_val"], fontSize=val_size, leading=val_size + 2.5,
    )
    n = len(items)
    gap = 3 * mm
    card_w = (CONTENT_W - gap * (n - 1)) / n
    cols: list[float] = []
    row_top = []
    row_bot = []
    for i, (val, lbl) in enumerate(items):
        if i > 0:
            cols.append(gap)
            row_top.append("")
            row_bot.append("")
        cols.append(card_w)
        row_top.append(Paragraph(escape(val), val_style))
        row_bot.append(Paragraph(escape(lbl), styles["kpi_lbl"]))

    tbl = Table([row_top, row_bot], colWidths=cols)
    ts = [("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    for i in range(n):
        c_idx = i * 2
        ts += [
            ("BACKGROUND", (c_idx, 0), (c_idx, 1), SURFACE),
            ("BOX", (c_idx, 0), (c_idx, 1), 0.55, BORDER_SOFT),
            ("ROUNDEDCORNERS", [8, 8, 8, 8]),
            ("LEFTPADDING", (c_idx, 0), (c_idx, 1), 10),
            ("RIGHTPADDING", (c_idx, 0), (c_idx, 1), 8),
            ("TOPPADDING", (c_idx, 0), (c_idx, 0), 8),
            ("BOTTOMPADDING", (c_idx, 0), (c_idx, 0), 1),
            ("TOPPADDING", (c_idx, 1), (c_idx, 1), 0),
            ("BOTTOMPADDING", (c_idx, 1), (c_idx, 1), 8),
        ]
    tbl.setStyle(TableStyle(ts))
    return tbl


def card_table(
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    styles: dict[str, ParagraphStyle],
    mono_cols: set[int] | None = None,
    bold_cols: set[int] | None = None,
    highlight_last: bool = False,
    pad_y: float = 5.4,
) -> Table:
    mono_cols = mono_cols or set()
    bold_cols = bold_cols or set()
    data = [[Paragraph(escape(h.upper()), styles["th"]) for h in headers]]
    for r_i, row in enumerate(rows):
        last = highlight_last and r_i == len(rows) - 1
        cells = []
        for c_i, val in enumerate(row):
            if last:
                st = styles["td_bold"]
            elif c_i in mono_cols:
                st = styles["td_mono"]
            elif c_i in bold_cols:
                st = styles["td_bold"]
            else:
                st = styles["td"]
            html_val = "<br/>".join(escape(part) for part in str(val).splitlines()) or ""
            cells.append(Paragraph(html_val, st))
        data.append(cells)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), SURFACE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SURFACE_ALT]),
        ("BOX", (0, 0), (-1, -1), 0.65, BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.65, BORDER),
        ("LINEBELOW", (0, 1), (-1, -2), 0.4, BORDER_SOFT),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, 0), 5.2),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5.2),
        ("TOPPADDING", (0, 1), (-1, -1), pad_y),
        ("BOTTOMPADDING", (0, 1), (-1, -1), pad_y),
    ]
    if highlight_last and len(data) > 1:
        ts += [
            ("BACKGROUND", (0, -1), (-1, -1), SURFACE),
            ("LINEABOVE", (0, -1), (-1, -1), 0.8, INK),
        ]
    tbl.setStyle(TableStyle(ts))
    return tbl


def info_card(flowables: list, pad_x: float = 11, pad_y: float = 9, bg=SURFACE_ALT, stroke=BORDER) -> Table:
    tbl = Table([[flowables]], colWidths=[CONTENT_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.65, stroke),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("LEFTPADDING", (0, 0), (-1, -1), pad_x),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad_x),
        ("TOPPADDING", (0, 0), (-1, -1), pad_y),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad_y),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return tbl


def three_card_row(styles: dict[str, ParagraphStyle], cards: list[tuple[str, str]]) -> Table:
    gap = 3 * mm
    cw = (CONTENT_W - 2 * gap) / 3
    row = [
        [Paragraph(escape(cards[0][0]), styles["card_title"]), Paragraph(cards[0][1], styles["card_body"])],
        "",
        [Paragraph(escape(cards[1][0]), styles["card_title"]), Paragraph(cards[1][1], styles["card_body"])],
        "",
        [Paragraph(escape(cards[2][0]), styles["card_title"]), Paragraph(cards[2][1], styles["card_body"])],
    ]
    tbl = Table([row], colWidths=[cw, gap, cw, gap, cw])
    ts = [("VALIGN", (0, 0), (-1, -1), "TOP")]
    for c_idx in (0, 2, 4):
        ts += [
            ("BACKGROUND", (c_idx, 0), (c_idx, 0), SURFACE_ALT),
            ("BOX", (c_idx, 0), (c_idx, 0), 0.6, BORDER),
            ("ROUNDEDCORNERS", [8, 8, 8, 8]),
            ("LEFTPADDING", (c_idx, 0), (c_idx, 0), 9),
            ("RIGHTPADDING", (c_idx, 0), (c_idx, 0), 9),
            ("TOPPADDING", (c_idx, 0), (c_idx, 0), 8),
            ("BOTTOMPADDING", (c_idx, 0), (c_idx, 0), 8),
        ]
    tbl.setStyle(TableStyle(ts))
    return tbl


def make_architecture_drawing() -> Drawing:
    """Framed monochrome M3 architecture diagram (180 x 58 mm)."""
    d = Drawing(CONTENT_W, 58 * mm)
    d.add(Rect(0, 0, CONTENT_W, 58 * mm, rx=8, ry=8, fillColor=WHITE, strokeColor=BORDER, strokeWidth=0.65))

    # Core engine frame
    d.add(Rect(4 * mm, 17 * mm, 121 * mm, 37 * mm, rx=6, ry=6, fillColor=SURFACE_ALT, strokeColor=INK, strokeWidth=0.8))
    d.add(Rect(8 * mm, 48.2 * mm, 42 * mm, 4.6 * mm, rx=2.3, ry=2.3, fillColor=INK, strokeColor=INK))
    d.add(String(29 * mm, 49.7 * mm, "CORE ENGINE · HEADLESS", fontName="Helvetica-Bold", fontSize=5.6, fillColor=WHITE, textAnchor="middle"))

    boxes = [
        (8, 33, 34, 12.2, "graph.ts", "Min-heap Dijkstra"),
        (47.5, 33, 34, 12.2, "locks.ts", "2-hop locks & DFS"),
        (87, 33, 34, 12.2, "signals.ts", "2-phase ETA control"),
        (8, 19.6, 54, 10.6, "vehicles.ts", "Physics, yield & reroute"),
        (67, 19.6, 54, 10.6, "benchmark.ts", "Paired A/B runner"),
    ]
    for x, y, bw, bh, title, sub in boxes:
        d.add(Rect(x * mm, y * mm, bw * mm, bh * mm, rx=4, ry=4, fillColor=WHITE, strokeColor=BORDER, strokeWidth=0.65))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.56) * mm, title, fontName="Courier-Bold", fontSize=6.5, fillColor=INK, textAnchor="middle"))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.21) * mm, sub, fontName="Helvetica", fontSize=5.3, fillColor=MUTED, textAnchor="middle"))

    for ax in (42, 81.5):
        d.add(Line(ax * mm, 39.1 * mm, (ax + 5.5) * mm, 39.1 * mm, strokeColor=INK, strokeWidth=0.75))
        d.add(Polygon([(ax + 5.5) * mm, 39.1 * mm, (ax + 4.1) * mm, 39.9 * mm, (ax + 4.1) * mm, 38.3 * mm], fillColor=INK, strokeColor=INK))

    # ML pipeline bar
    d.add(Rect(4 * mm, 4 * mm, 121 * mm, 10.5 * mm, rx=5, ry=5, fillColor=SURFACE, strokeColor=BORDER, strokeWidth=0.6))
    d.add(String(32 * mm, 9.8 * mm, "ml/train_signal_model.py", fontName="Courier-Bold", fontSize=6.3, fillColor=INK, textAnchor="middle"))
    d.add(String(32 * mm, 6.0 * mm, "3,600 rollouts · seed 42 · NumPy", fontName="Helvetica", fontSize=5.2, fillColor=MUTED, textAnchor="middle"))
    d.add(Line(62 * mm, 9.2 * mm, 71 * mm, 9.2 * mm, strokeColor=INK, strokeWidth=0.75))
    d.add(Polygon([71 * mm, 9.2 * mm, 69.6 * mm, 10.0 * mm, 69.6 * mm, 8.4 * mm], fillColor=INK, strokeColor=INK))
    d.add(String(97 * mm, 9.8 * mm, "signalPredictor.ts", fontName="Courier-Bold", fontSize=6.3, fillColor=INK, textAnchor="middle"))
    d.add(String(97 * mm, 6.0 * mm, "6 → 12 tanh → 1 (97 params)", fontName="Helvetica", fontSize=5.2, fillColor=MUTED, textAnchor="middle"))
    d.add(Line(104 * mm, 14.5 * mm, 104 * mm, 33 * mm, strokeColor=LIGHT, strokeWidth=0.65, strokeDashArray=[2, 2]))

    # Web interface harness
    d.add(Rect(131 * mm, 4 * mm, 45 * mm, 50 * mm, rx=6, ry=6, fillColor=SURFACE_ALT, strokeColor=BORDER, strokeWidth=0.7, strokeDashArray=[3, 2]))
    d.add(Rect(135 * mm, 48.2 * mm, 37 * mm, 4.6 * mm, rx=2.3, ry=2.3, fillColor=SURFACE, strokeColor=BORDER, strokeWidth=0.5))
    d.add(String(153.5 * mm, 49.7 * mm, "WEB TEST INTERFACE", fontName="Helvetica-Bold", fontSize=5.4, fillColor=MUTED, textAnchor="middle"))

    for y, title, sub in [
        (35.0, "engine.ts", "Canvas renderer"),
        (21.5, "page.tsx", "Control shell"),
        (8.0, "ReferenceTabs", "Console & specs"),
    ]:
        d.add(Rect(135 * mm, y * mm, 37 * mm, 10.2 * mm, rx=4, ry=4, fillColor=WHITE, strokeColor=BORDER_SOFT, strokeWidth=0.6))
        d.add(String(153.5 * mm, (y + 5.8) * mm, title, fontName="Courier-Bold", fontSize=6.1, fillColor=TEXT, textAnchor="middle"))
        d.add(String(153.5 * mm, (y + 2.1) * mm, sub, fontName="Helvetica", fontSize=5.1, fillColor=MUTED, textAnchor="middle"))

    d.add(Line(125 * mm, 39.1 * mm, 131 * mm, 39.1 * mm, strokeColor=INK, strokeWidth=0.7, strokeDashArray=[2, 2]))
    d.add(Circle(125 * mm, 39.1 * mm, 0.9 * mm, fillColor=INK, strokeColor=INK))
    return d


def make_benchmark_chart() -> Drawing:
    """Framed monochrome M3 horizontal bar chart (180 x 43 mm)."""
    d = Drawing(CONTENT_W, 43 * mm)
    d.add(Rect(0, 0, CONTENT_W, 43 * mm, rx=8, ry=8, fillColor=SURFACE_ALT, strokeColor=BORDER, strokeWidth=0.65))

    d.add(Rect(102 * mm, 36.8 * mm, 5 * mm, 2.5 * mm, rx=1.2, ry=1.2, fillColor=BAR_BASE, strokeColor=BAR_BASE))
    d.add(String(109 * mm, 37.0 * mm, "Baseline (fixed 16s)", fontName="Helvetica", fontSize=5.9, fillColor=MUTED))
    d.add(Rect(142 * mm, 36.8 * mm, 5 * mm, 2.5 * mm, rx=1.2, ry=1.2, fillColor=INK, strokeColor=INK))
    d.add(String(149 * mm, 37.0 * mm, "Aven (ML + ETA)", fontName="Helvetica-Bold", fontSize=5.9, fillColor=INK))

    bar_x = 53 * mm
    bar_max = 94 * mm
    max_sec = 120.0
    for idx, (route, meta, bt, bs, at, ast, pct) in enumerate(BENCHMARKS):
        y = [24.8, 14.0, 3.2][idx] * mm
        if idx > 0:
            d.add(Line(5 * mm, y + 9.2 * mm, CONTENT_W - 5 * mm, y + 9.2 * mm, strokeColor=BORDER_SOFT, strokeWidth=0.45))
        d.add(String(5.5 * mm, y + 4.3 * mm, route, fontName="Helvetica-Bold", fontSize=6.6, fillColor=INK))
        d.add(String(5.5 * mm, y + 1.0 * mm, meta, fontName="Helvetica", fontSize=5.5, fillColor=MUTED))

        bw = max(2.0 * mm, (bt / max_sec) * bar_max)
        aw = max(2.0 * mm, (at / max_sec) * bar_max)
        d.add(Rect(bar_x, y + 4.1 * mm, bw, 2.7 * mm, rx=1.3, ry=1.3, fillColor=BAR_BASE, strokeColor=BAR_BASE))
        d.add(String(bar_x + bw + 2.2 * mm, y + 4.3 * mm, f"{bt:.1f}s ({bs} stops)", fontName="Courier", fontSize=5.6, fillColor=MUTED))
        d.add(Rect(bar_x, y + 0.5 * mm, aw, 2.7 * mm, rx=1.3, ry=1.3, fillColor=INK, strokeColor=INK))
        d.add(String(bar_x + aw + 2.2 * mm, y + 0.7 * mm, f"{at:.1f}s ({ast} stops)  ·  -{pct:.1f}%", fontName="Courier-Bold", fontSize=5.8, fillColor=INK))
    return d


# ---------------------------------------------------------------------------
# 1. Source Code Deposit PDF (First 10 + Last 10 unredacted pages)
# ---------------------------------------------------------------------------
def build_source_deposit_pdf() -> tuple[int, int, int]:
    lines_all: list[tuple[str, int, str]] = []
    file_stats: list[tuple[str, int]] = []
    total_lines = 0

    for rel in CORE_SOURCE_FILES:
        raw_lines = (ROOT / rel).read_text(encoding="utf-8").splitlines()
        file_stats.append((rel, len(raw_lines)))
        total_lines += len(raw_lines)
        lines_all.append((rel, 0, f"=== FILE: {rel} ({len(raw_lines)} lines) ==="))
        for idx, line in enumerate(raw_lines, start=1):
            wrapped = textwrap.wrap(
                line.expandtabs(2) if line else " ", width=102,
                replace_whitespace=False, drop_whitespace=False,
            ) or [" "]
            for part_i, part in enumerate(wrapped):
                lines_all.append((rel, idx if part_i == 0 else -1, part))
        lines_all.append((rel, 0, " "))

    lines_per_page = 66
    pages = [lines_all[i : i + lines_per_page] for i in range(0, len(lines_all), lines_per_page)]
    total_pages = len(pages)
    selected = (
        [(i + 1, p, "FULL") for i, p in enumerate(pages)]
        if total_pages <= 20
        else [(i + 1, pages[i], "FIRST 10") for i in range(10)]
        + [(total_pages - 10 + i + 1, pages[total_pages - 10 + i], "LAST 10") for i in range(10)]
    )
    mode_desc = f"Pages 1–10 and {total_pages - 9}–{total_pages} of {total_pages} unredacted core pages"

    out_path = DOCS / "aven_Source_Code_Deposit.pdf"
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4

    # Card-framed monochrome M3 cover
    c.setFillColor(INK)
    c.roundRect(MARGIN, h - 50 * mm, CONTENT_W, 35 * mm, 10, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#A1A1AA"))
    c.setFont("Helvetica-Bold", 6.9)
    c.drawString(MARGIN + 7 * mm, h - 22.5 * mm, "INDIA COPYRIGHT OFFICE  ·  FORM XIV SOURCE CODE DEPOSIT")
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(MARGIN + 7 * mm, h - 32.5 * mm, TITLE)
    c.setFillColor(colors.HexColor("#E4E4E7"))
    c.setFont("Helvetica", 9.6)
    c.drawString(MARGIN + 7 * mm, h - 39.5 * mm, SUBTITLE)

    # 4 framed KPI tiles
    gap = 3 * mm
    cw = (CONTENT_W - 3 * gap) / 4
    y_kpi = h - 72 * mm
    for i, (val, lbl) in enumerate([
        (str(len(file_stats)), "Core files"),
        (f"{total_lines:,}", "Source lines"),
        (str(total_pages), "Total pages"),
        (str(len(selected)), "Deposited pages"),
    ]):
        tx = MARGIN + i * (cw + gap)
        c.setFillColor(SURFACE)
        c.setStrokeColor(BORDER_SOFT)
        c.roundRect(tx, y_kpi, cw, 16.5 * mm, 8, stroke=1, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 13.5)
        c.drawString(tx + 4 * mm, y_kpi + 8.6 * mm, val)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 6.7)
        c.drawString(tx + 4 * mm, y_kpi + 3.4 * mm, lbl)

    # Details card
    y = h - 84 * mm
    c.setFillColor(INK)
    c.setLineWidth(2.4)
    c.line(MARGIN, y + 3.5 * mm, MARGIN, y - 0.5 * mm)
    c.setFont("Helvetica-Bold", 8.6)
    c.drawString(MARGIN + 3.2 * mm, y, "Deposit Details")
    y -= 4 * mm
    rows_meta = [
        ("Title", FULL_TITLE),
        ("Institution", f"{ZEAL_NAME} (Dept. of AIML)"),
        ("Owner", OWNER_NAME),
        ("Category", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"),
        ("Format", mode_desc),
        ("Scope", "Core headless engine and ML trainer (no redactions)"),
        ("Exclusions", "Third-party packages and fonts listed in NOTICE.md"),
        ("Date", TODAY),
    ]
    card_h = len(rows_meta) * 7 * mm + 2 * mm
    c.setFillColor(WHITE)
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.65)
    c.roundRect(MARGIN, y - card_h, CONTENT_W, card_h, 8, stroke=1, fill=1)
    ry = y - 5.4 * mm
    for idx, (k, v) in enumerate(rows_meta):
        if idx > 0:
            c.setStrokeColor(BORDER_SOFT)
            c.setLineWidth(0.4)
            c.line(MARGIN + 3 * mm, ry + 4.3 * mm, w - MARGIN - 3 * mm, ry + 4.3 * mm)
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Bold", 7.3)
        c.drawString(MARGIN + 4 * mm, ry, k)
        c.setFillColor(TEXT)
        c.setFont("Helvetica", 7.8)
        c.drawString(MARGIN + 34 * mm, ry, v)
        ry -= 7 * mm

    # Core file index card
    y = y - card_h - 10 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(2.4)
    c.line(MARGIN, y + 3.5 * mm, MARGIN, y - 0.5 * mm)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 8.6)
    c.drawString(MARGIN + 3.2 * mm, y, "Core File Index")
    y -= 4 * mm
    idx_h = (len(file_stats) + 1) * 6.5 * mm
    c.setFillColor(WHITE)
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.65)
    c.roundRect(MARGIN, y - idx_h, CONTENT_W, idx_h, 8, stroke=1, fill=1)
    c.setFillColor(SURFACE)
    c.rect(MARGIN + 0.5, y - 6.5 * mm, CONTENT_W - 1, 6.5 * mm, stroke=0, fill=1)
    c.setFillColor(MUTED)
    c.setFont("Helvetica-Bold", 6.6)
    c.drawString(MARGIN + 4 * mm, y - 4.4 * mm, "REPOSITORY PATH")
    c.drawRightString(w - MARGIN - 4 * mm, y - 4.4 * mm, "LINES")
    ry = y - 10.8 * mm
    for i, (rel, count) in enumerate(file_stats):
        if i % 2 == 1:
            c.setFillColor(SURFACE_ALT)
            c.rect(MARGIN + 0.5, ry - 2.1 * mm, CONTENT_W - 1, 6.4 * mm, stroke=0, fill=1)
        c.setFillColor(TEXT)
        c.setFont("Courier", 7.3)
        c.drawString(MARGIN + 4 * mm, ry, rel)
        c.setFillColor(MUTED)
        c.setFont("Courier", 7.3)
        c.drawRightString(w - MARGIN - 4 * mm, ry, str(count))
        ry -= 6.5 * mm

    # Authors / collaborators card
    y = y - idx_h - 10 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(2.4)
    c.line(MARGIN, y + 3.5 * mm, MARGIN, y - 0.5 * mm)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 8.6)
    c.drawString(MARGIN + 3.2 * mm, y, "Owner & Collaborators")
    y -= 4 * mm
    auth_h = 22 * mm
    c.setFillColor(SURFACE_ALT)
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.65)
    c.roundRect(MARGIN, y - auth_h, CONTENT_W, auth_h, 8, stroke=1, fill=1)
    ry = y - 6.0 * mm
    for row_i in range(0, len(AUTHORS_PUBLIC), 2):
        for col_i, (roll, name) in enumerate(AUTHORS_PUBLIC[row_i : row_i + 2]):
            ox = MARGIN + 4.5 * mm + col_i * 86 * mm
            c.setFillColor(MUTED)
            c.setFont("Courier-Bold", 7.2)
            c.drawString(ox, ry, roll)
            c.setFillColor(TEXT)
            c.setFont("Helvetica", 7.6)
            tag = " (Owner)" if roll == PRIMARY_APPLICANT_ROLL else " (Collaborator)"
            c.drawString(ox + 11 * mm, ry, name + tag)
        ry -= 6.2 * mm

    c.setStrokeColor(BORDER_SOFT)
    c.setLineWidth(0.55)
    c.line(MARGIN, 12.5 * mm, w - MARGIN, 12.5 * mm)
    c.setFillColor(LIGHT)
    c.setFont("Helvetica", 6.8)
    c.drawString(MARGIN, 8.6 * mm, f"{COPYRIGHT}  ·  {TODAY}")
    c.drawRightString(w - MARGIN, 8.6 * mm, "Cover")
    c.showPage()

    # Unredacted code pages
    for idx_in_dep, (orig_page_num, page_lines, section_tag) in enumerate(selected, start=1):
        c.setFillColor(SURFACE)
        c.rect(0, h - 12.5 * mm, w, 12.5 * mm, stroke=0, fill=1)
        c.setStrokeColor(BORDER_SOFT)
        c.line(0, h - 12.5 * mm, w, h - 12.5 * mm)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 7.6)
        c.drawString(MARGIN, h - 8.1 * mm, TITLE)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 6.9)
        c.drawRightString(w - MARGIN - 22 * mm, h - 8.1 * mm, f"Source p. {orig_page_num} / {total_pages}  ·  {idx_in_dep} of {len(selected)}")
        c.setFillColor(INK)
        c.roundRect(w - MARGIN - 19 * mm, h - 10.2 * mm, 19 * mm, 4.7 * mm, 5, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 5.6)
        c.drawCentredString(w - MARGIN - 9.5 * mm, h - 8.6 * mm, section_tag)

        y_line = h - 18.0 * mm
        for _, line_no, text in page_lines:
            if line_no == 0 and text.startswith("=== FILE:"):
                c.setFillColor(SURFACE)
                c.roundRect(MARGIN - 1 * mm, y_line - 1.1 * mm, CONTENT_W + 2 * mm, 4.0 * mm, 2, stroke=0, fill=1)
                c.setFillColor(INK)
                c.setFont("Courier-Bold", 6.7)
                c.drawString(MARGIN + 1 * mm, y_line, text)
            else:
                if line_no > 0:
                    c.setFillColor(LIGHT)
                    c.setFont("Courier", 6.0)
                    c.drawRightString(MARGIN + 6.8 * mm, y_line, str(line_no))
                c.setFillColor(TEXT)
                c.setFont("Courier", 6.2)
                c.drawString(MARGIN + 9.0 * mm, y_line, text)
            y_line -= 3.92 * mm

        c.setStrokeColor(BORDER_SOFT)
        c.line(MARGIN, 11.2 * mm, w - MARGIN, 11.2 * mm)
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 6.5)
        c.drawString(MARGIN, 7.6 * mm, COPYRIGHT)
        c.drawRightString(w - MARGIN, 7.6 * mm, f"Page {orig_page_num} of {total_pages}")
        c.showPage()

    c.save()
    return len(file_stats), total_lines, total_pages


# ---------------------------------------------------------------------------
# 2. Detailed Form XIV, SoP (14 items), SoFP & Collaborator NOC (3 pages)
# ---------------------------------------------------------------------------
def build_form_xiv_draft_pdf() -> None:
    out_path = DOCS / "aven_Form_XIV_Draft.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=15.5 * mm, bottomMargin=15.5 * mm,
        title="Aven Form XIV", author="Ajinkya Ganesh Deore",
    )

    owner = next(
        (row for row in AUTHORS_PRIVATE if row[0] == PRIMARY_APPLICANT_ROLL),
        (PRIMARY_APPLICANT_ROLL, "Ajinkya Ganesh Deore", "[EMAIL]", "[MOBILE]"),
    )
    story = [
        # ---------------- PAGE 1: Form XIV (Mirrors copyright.gov.in) ----------------
        hero_card(
            styles,
            f"{ZEAL_NAME}  ·  Dept. of AIML",
            "Form XIV",
            FULL_TITLE,
            "APPLICATION FOR REGISTRATION OF COPYRIGHT  ·  SECTION 45, COPYRIGHT ACT, 1957",
        ),
        Spacer(1, 9),
        info_card([
            Paragraph(
                "To,<br/>"
                "<b>The Registrar of Copyrights,</b> Copyright Office, DPIIT, Ministry of Commerce and Industry,<br/>"
                "Bouddhik Sampada Bhawan, Plot No. 32, Sector 14, Dwarka, New Delhi – 110078.",
                styles["body"],
            ),
            Spacer(1, 5),
            Paragraph(
                "Sir,<br/>"
                "In accordance with Section 45 of the Copyright Act, 1957 (14 of 1957), I hereby apply for registration "
                "of copyright and request that entries may be made in the Register of Copyrights as per the enclosed "
                "Statement of Particulars.",
                styles["body"],
            ),
        ], pad_x=11, pad_y=9, bg=SURFACE_ALT),
        Spacer(1, 9),
        section_heading(styles, "Form XIV Declarations", "Matched to copyright.gov.in"),
        card_table(
            ["Clause", "Statutory Statement / Portal Entry"],
            [
                ["1", "I also send herewith duly completed the Statement of Further Particulars relating to the work (Page 2)."],
                ["2", f"Rule 70 Party Notices (Copyright Rules, 2013): Dispatched on {TODAY} to the 5 project collaborators listed on Page 3 (Ajinkya Ganesh Deore applies as sole owner and applicant). Signed Collaborator No Objection Certificate is enclosed on Page 3."],
                ["3", f"Communication Address:\nAjinkya Ganesh Deore\n{ZEAL_ADDRESS}\nDistrict: Pune  ·  State: Maharashtra  ·  Country: India  ·  Nationality: Indian\nMobile: {owner[3]}  ·  Email: {owner[2]}"],
                ["4", "I hereby declare that to the best of my knowledge and belief, no person, other than to whom a notice has been sent as per paragraph 2 above, has any claim or interest or dispute to my copyright of this work or its use by me."],
                ["5", "I hereby verify that the particulars given in this Form and the Statement of Particulars and Statement of Further Particulars are true to the best of my knowledge, belief, and information, and nothing has been concealed therefrom."],
            ],
            [16 * mm, 164 * mm],
            styles,
            mono_cols={0},
            pad_y=7.0,
        ),
        Spacer(1, 9),
        section_heading(styles, "Applicant Details & Verification"),
        info_card([
            Table(
                [[
                    Paragraph(
                        f"<b>Applicant &amp; Sole Owner:</b> {escape(OWNER_NAME)}<br/>"
                        f"<b>Institution:</b> {escape(ZEAL_NAME)} ({escape(ZEAL_DEPT)})<br/>"
                        "<b>Statutory Fee (Literary / Software):</b> INR 500<br/>"
                        "<b>Source Deposit:</b> aven_Source_Code_Deposit.pdf",
                        styles["td"],
                    ),
                    Paragraph(
                        "<b>Place:</b> Pune<br/>"
                        f"<b>Date:</b> {TODAY}<br/><br/>"
                        "<font size='6.8' color='#71717A'>Applicant Signature: _________________________</font>",
                        styles["td"],
                    ),
                ]],
                colWidths=[106 * mm, 64 * mm],
                style=TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]),
            ),
        ], pad_x=11, pad_y=10, bg=SURFACE),
        Spacer(1, 8),
        section_heading(styles, "Portal Upload & Reference Checklist"),
        card_table(
            ["Item", "Document / Reference", "Status"],
            [
                ["1", "Form XIV + Statement of Particulars + Statement of Further Particulars (online portal)", "[  ] Submitted"],
                ["2", "aven_Source_Code_Deposit.pdf — Pages 1–10 & 36–45 of 45 (unredacted, 8 core files, 2,884 lines)", "[  ] Uploaded"],
                ["3", "Signed Declaration & Collaborator NOC (Page 3 scanned to PDF)", "[  ] Uploaded"],
                ["4", "Payment Gateway Fee Receipt + Acknowledgement Slip + Official Diary Number", "[  ] Saved"],
            ],
            [14 * mm, 134 * mm, 32 * mm],
            styles,
            mono_cols={0, 2},
            pad_y=5.6,
        ),

        # ---------------- PAGE 2: Complete SoP (14 items) & SoFP ----------------
        PageBreak(),
        section_heading(styles, "Statement of Particulars", "Copyright Rules, 2013  ·  Items 1–14"),
        card_table(
            ["#", "Statutory Particular", "Entry"],
            [
                ["1", "Registration Number (if any)", "N/A (Fresh copyright registration application)"],
                ["2", "Applicant Name, Address & Nationality", f"Ajinkya Ganesh Deore (TA30)\n{ZEAL_ADDRESS}\nNationality: Indian"],
                ["3", "Nature of Applicant's Interest", "Sole Owner & Author"],
                ["4", "Class & Description of Work", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957). Interface-agnostic emergency traffic corridor scheduling, DBMS transaction-locking, calm 2-phase signal control, ETA-gated preemption, and 97-parameter adaptive MLP controller."],
                ["5", "Title of the Work", FULL_TITLE],
                ["6", "Language of the Work", "TypeScript, Python (source code deposit)"],
                ["7", "Author Name, Address & Nationality", f"Ajinkya Ganesh Deore (TA30)\n{ZEAL_ADDRESS}\nNationality: Indian (5 project collaborators listed on Page 3)"],
                ["8", "Published or Unpublished", "[  ] Unpublished        [  ] Published"],
                ["9", "Year, Country & Publisher (if published)", "2027, India  ·  Publisher: Ajinkya Ganesh Deore (github.com/SyntaXPixel/aven) — mark N/A if filed as Unpublished"],
                ["10", "Subsequent Publications", "N/A"],
                ["11", "Owner(s) of Rights", f"{OWNER_NAME} — Sole Owner (with signed Collaborator NOC enclosed on Page 3)"],
                ["12", "Person(s) Authorized to Assign / License", OWNER_NAME],
                ["13", "Artistic Work / Trade Marks Check", "N/A (Literary Work — Computer Software)"],
                ["14", "Work Deposit Attached", "aven_Source_Code_Deposit.pdf — first 10 and last 10 unredacted pages (pp. 1–10 & 36–45 of 45) covering 8 core engine & ML files (2,884 lines)"],
            ],
            [11 * mm, 53 * mm, 116 * mm],
            styles,
            mono_cols={0},
            bold_cols={1},
            pad_y=4.8,
        ),
        Spacer(1, 9),
        section_heading(styles, "Statement of Further Particulars", "Literary / Computer Software"),
        card_table(
            ["Item", "Declaration Question", "Response"],
            [
                ["(1)(a)", "Is the work to be registered original?", "Yes"],
                ["(1)(b)", "Is it a translation of a work in the public domain?", "No"],
                ["(1)(c)", "Is it a translation of a work in which copyright subsists?", "No"],
                ["(1)(d)", "Is it an adaptation of a work in the public domain?", "No"],
                ["(1)(e)", "Is it an adaptation of a work in which copyright subsists?", "No"],
                ["(2)", "Remarks & Third-Party Exclusions", "All third-party libraries and web fonts are excluded per NOTICE.md (Next.js, React, Tailwind CSS, TypeScript, ESLint, NumPy, ReportLab, Plus Jakarta Sans, JetBrains Mono)."],
            ],
            [18 * mm, 76 * mm, 86 * mm],
            styles,
            mono_cols={0},
            pad_y=5.2,
        ),

        # ---------------- PAGE 3: Owner & Collaborators + Detailed NOC ----------------
        PageBreak(),
        section_heading(styles, "Owner & Collaborators", "Nationality: Indian  ·  1 Owner + 5 Collaborators"),
        card_table(
            ["Roll", "Full Name", "Role", "Email / Phone", "Address"],
            [
                [
                    r,
                    n,
                    "Owner & Author" if r == PRIMARY_APPLICANT_ROLL else "Collaborator",
                    f"{e}\n{p}",
                    ZEAL_ADDRESS,
                ]
                for r, n, e, p in AUTHORS_PRIVATE
            ],
            [13 * mm, 36 * mm, 24 * mm, 48 * mm, 59 * mm],
            styles,
            mono_cols={0},
            pad_y=5.4,
        ),
        Spacer(1, 10),
        section_heading(styles, "Collaborator No Objection Certificate (NOC)", "Place: Pune"),
        info_card([
            Paragraph(
                f"We, the undersigned team members of <b>{escape(ZEAL_NAME)}</b> ({escape(ZEAL_DEPT)}), "
                f"hereby declare in respect of the software work titled <b>\"{escape(FULL_TITLE)}\"</b> "
                "(source code deposit: <i>aven_Source_Code_Deposit.pdf</i>, 8 core engine &amp; ML files, 2,884 lines) that:",
                styles["body"],
            ),
            Spacer(1, 4),
            Paragraph(
                "1. The deposited source code is original work cleared for copyright registration, and no third-party "
                "proprietary or copyleft code has been copied into the core engine.<br/>"
                f"2. Each collaborator unconditionally grants <b>no objection</b> to <b>{escape(OWNER_NAME)}</b> "
                "filing Form XIV and being registered as the <b>sole owner, applicant, and copyright holder</b> "
                "of the work in the Register of Copyrights.<br/>"
                "3. This certificate is executed voluntarily by all signatories present together at Pune.",
                styles["body"],
            ),
        ], pad_x=11, pad_y=9, bg=SURFACE),
        Spacer(1, 9),
        Table(
            [
                [
                    Paragraph(
                        f"<b>{escape(AUTHORS_PRIVATE[i][1])}</b><br/>"
                        f"<font size='6.8' color='#52525B'>{AUTHORS_PRIVATE[i][0]}  ·  "
                        f"{'Owner &amp; Author' if AUTHORS_PRIVATE[i][0] == PRIMARY_APPLICANT_ROLL else 'Collaborator'}  ·  "
                        f"{AUTHORS_PRIVATE[i][3]}</font><br/><br/><br/>"
                        "<font size='6.6' color='#71717A'>Signature: _____________________   Date: ___/___/2027</font>",
                        styles["td"],
                    )
                    for i in (row_start, row_start + 1)
                ]
                for row_start in (0, 2, 4)
            ],
            colWidths=[90 * mm, 90 * mm],
            rowHeights=[28 * mm, 28 * mm, 28 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.65, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.55, BORDER_SOFT),
                ("ROUNDEDCORNERS", [8, 8, 8, 8]),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]),
        ),
        Spacer(1, 8),
        info_card([
            Paragraph(
                "<b>Reference:</b> All third-party packages and fonts referenced in <i>package.json</i> and "
                "<i>NOTICE.md</i> remain governed by their respective open-source licenses and are not claimed "
                "under this registration. Source repository: <i>https://github.com/SyntaXPixel/aven</i>.",
                styles["small"],
            ),
        ], pad_x=10, pad_y=6.5, bg=SURFACE_ALT),
    ]

    doc.build(story, onFirstPage=make_chrome("Form XIV", 3), onLaterPages=make_chrome("Form XIV", 3))


def make_cover_emblem() -> Drawing:
    """Minimal monochrome vector mark echoing src/app/icon.svg (22 x 22 mm)."""
    d = Drawing(22 * mm, 22 * mm)
    d.add(Rect(0, 0, 22 * mm, 22 * mm, rx=5.5 * mm, ry=5.5 * mm, fillColor=INK, strokeColor=INK))
    d.add(Rect(9.2 * mm, 2.8 * mm, 3.6 * mm, 16.4 * mm, rx=1.1 * mm, ry=1.1 * mm, fillColor=colors.HexColor("#52525B"), strokeColor=None))
    d.add(Rect(2.8 * mm, 9.2 * mm, 16.4 * mm, 3.6 * mm, rx=1.1 * mm, ry=1.1 * mm, fillColor=colors.HexColor("#52525B"), strokeColor=None))
    d.add(Rect(10.4 * mm, 3.4 * mm, 1.2 * mm, 15.2 * mm, rx=0.6 * mm, ry=0.6 * mm, fillColor=WHITE, strokeColor=None))
    d.add(Rect(3.4 * mm, 10.4 * mm, 15.2 * mm, 1.2 * mm, rx=0.6 * mm, ry=0.6 * mm, fillColor=colors.HexColor("#A1A1AA"), strokeColor=None))
    d.add(Circle(11 * mm, 11 * mm, 3.6 * mm, fillColor=INK, strokeColor=WHITE, strokeWidth=1.0))
    d.add(Circle(11 * mm, 11 * mm, 1.5 * mm, fillColor=WHITE, strokeColor=None))
    return d


# ---------------------------------------------------------------------------
# 3. Executive Student Submission Dossier PDF (4 pages + merged Annexures A/B)
# ---------------------------------------------------------------------------
def build_college_submission_dossier_pdf(ml: dict) -> None:
    out_path = DOCS / "aven_College_Submission_Dossier.pdf"
    body_path = DOCS / "_aven_dossier_body.tmp.pdf"
    styles = make_styles()
    diary_no = FILING.get("diaryNo", "")
    filing_date = FILING.get("filingDate", "")
    receipt_no = FILING.get("receiptNo", "")
    request_no = FILING.get("requestNo", "")
    tx_dt = FILING.get("transactionDateTime", "")
    amount_full = FILING.get("amount", "")
    amount_short = FILING.get("amountShort", "INR 500")
    tx_id = FILING.get("transactionId", "")
    cin_ref = FILING.get("cinRefNo", "")
    eack_ref = FILING.get("eAckRefId", "")
    bank_name = FILING.get("bankName", "")
    status = FILING.get("status", "")
    branch = FILING.get("branch", "")
    reg_title = FILING.get("registeredTitle", FULL_TITLE)
    receipt_pdf = Path(FILING.get("annexureReceiptPdf", ""))
    eack_pdf = Path(FILING.get("annexureEAckPdf", ""))
    has_annex = bool(receipt_pdf.is_file() and eack_pdf.is_file())
    total_pages = 7 if has_annex else 5

    doc = SimpleDocTemplate(
        str(body_path), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=15.5 * mm, bottomMargin=15.5 * mm,
        title="Aven Copyright Filing Dossier", author="Ajinkya Ganesh Deore",
    )
    m = ml["metrics"]

    cover_owner_rows = [
        [r, n, "Owner & Author" if r == PRIMARY_APPLICANT_ROLL else "Collaborator"]
        for r, n, _, _ in AUTHORS_PRIVATE
    ]
    cover_pill = (
        f"FILED  ·  DIARY NO. {diary_no}  ·  {filing_date}"
        if diary_no
        else "COPYRIGHT FILING DOSSIER  ·  LITERARY WORK (COMPUTER SOFTWARE)"
    )

    story = [
        # ---------------- PAGE 1: Official Minimal Cover Sheet ----------------
        Spacer(1, 22),
        Paragraph(
            f"<b>{escape(ZEAL_NAME.upper())}</b>",
            ParagraphStyle("cv_inst", fontName="Helvetica-Bold", fontSize=11.0, leading=15, textColor=INK, alignment=1),
        ),
        Paragraph(
            escape(ZEAL_DEPT),
            ParagraphStyle("cv_dept", fontName="Helvetica", fontSize=9.0, leading=13, textColor=MUTED, alignment=1, spaceAfter=10),
        ),
        Table(
            [[""]],
            colWidths=[CONTENT_W],
            rowHeights=[1],
            style=TableStyle([
                ("LINEABOVE", (0, 0), (-1, 0), 0.75, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]),
        ),

        Spacer(1, 52),
        Paragraph(
            "PATENT LAW FOR ENGINEERS &amp; SCIENTISTS  ·  CIE-II, ACTIVITY 3",
            ParagraphStyle("cv_ov", fontName="Helvetica", fontSize=8.0, leading=11, textColor=MUTED, alignment=1, spaceAfter=12),
        ),
        Paragraph(
            TITLE,
            ParagraphStyle("cv_title", fontName="Helvetica-Bold", fontSize=40, leading=44, textColor=INK, alignment=1, spaceAfter=8),
        ),
        Paragraph(
            "Emergency Traffic Corridor &amp; Transaction Locking Engine",
            ParagraphStyle("cv_sub", fontName="Helvetica", fontSize=12.5, leading=17, textColor=TEXT, alignment=1, spaceAfter=18),
        ),
        Table(
            [[""]],
            colWidths=[32 * mm],
            hAlign="CENTER",
            rowHeights=[1],
            style=TableStyle([
                ("LINEABOVE", (0, 0), (-1, 0), 1.1, INK),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]),
        ),
        Spacer(1, 14),
        Paragraph(
            "Copyright Filing Dossier",
            ParagraphStyle("cv_doc", fontName="Helvetica", fontSize=10.5, leading=14, textColor=MUTED, alignment=1, spaceAfter=5),
        ),
        Paragraph(
            f"<b>Diary No. {escape(diary_no)}</b>  ·  {escape(filing_date)}" if diary_no else "2027",
            ParagraphStyle("cv_ref", fontName="Helvetica", fontSize=9.2, leading=13, textColor=INK, alignment=1),
        ),

        Spacer(1, 58),
        section_heading(styles, "Submitted By"),
        card_table(
            ["Roll", "Name", "Role"],
            cover_owner_rows,
            [24 * mm, 108 * mm, 48 * mm],
            styles,
            mono_cols={0},
            bold_cols={1},
            pad_y=6.5,
        ),

        Spacer(1, 46),
        Paragraph(
            "Academic Year 2026–27  ·  Narhe, Pune 411041",
            ParagraphStyle("cv_foot", fontName="Helvetica", fontSize=8.0, leading=11, textColor=LIGHT, alignment=1),
        ),

        # ---------------- PAGE 2: Official Filing Record & Team ----------------
        PageBreak(),
        section_heading(styles, "Official Filing Record", "Government of India  ·  Copyright Office"),
        card_table(
            ["Field", "Official Entry"],
            [
                ["Official Diary No.", diary_no or "Pending"],
                ["Form / Category", "Form-XIV  ·  Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"],
                ["Registered Title", reg_title],
                ["Receipt No. / Request No.", f"{receipt_no}  /  {request_no}" if receipt_no else "Pending"],
                ["Filing Date & Time", tx_dt or filing_date or "Pending"],
                ["Branch / Payment Status", f"{branch}  ·  {status}" if branch else status or "Pending"],
                ["Fee Paid", f"{amount_full}  ·  Online" if amount_full else "INR 500"],
                ["Transaction Id", tx_id or "Pending"],
                ["CIN / Merchant Order Code", cin_ref or "Pending"],
                ["E-Ack Reference Id", f"{eack_ref}  ·  {bank_name}" if eack_ref else "Pending"],
                ["Applicant / Sole Owner", OWNER_NAME],
                ["Institution", f"{ZEAL_NAME}, Survey No. 39, Narhe-Dhayari Rd, Narhe, Pune 411041"],
                ["Publication Status", "Published — 2027, India (Publisher: Ajinkya Ganesh Deore)"],
                ["Source Repository", "https://github.com/SyntaXPixel/aven"],
            ],
            [50 * mm, 130 * mm],
            styles,
            bold_cols={0},
            pad_y=5.2,
        ),
        Spacer(1, 12),
        section_heading(styles, "Project Team", "1 Owner + 5 Collaborators"),
        card_table(
            ["Roll", "Full Name", "Role", "Email / Phone", "Address"],
            [
                [
                    r,
                    n,
                    "Owner & Author" if r == PRIMARY_APPLICANT_ROLL else "Collaborator",
                    f"{e}\n{p}",
                    f"{ZEAL_NAME}, Narhe, Pune 411041",
                ]
                for r, n, e, p in AUTHORS_PRIVATE
            ],
            [13 * mm, 36 * mm, 24 * mm, 47 * mm, 60 * mm],
            styles,
            mono_cols={0},
            pad_y=4.4,
        ),
        Spacer(1, 12),
        section_heading(styles, "Enclosed Documents & Annexures"),
        card_table(
            ["Annexure", "Document", "Reference"],
            [
                ["A", "Signature Sheet (Owner & Collaborators)", "Page 5  ·  All 6 members"],
                ["B", "Official Payment Receipt (Government of India, Copyright Office)", f"Page 6  ·  Receipt {receipt_no}" if has_annex else "Separate PDF"],
                ["C", "E-Acknowledgement Receipt (Payment Confirmation)", f"Page 7  ·  {eack_ref}" if has_annex else "Separate PDF"],
                ["D", "Unredacted Core Source Code Deposit (First 10 & Last 10 pages)", "aven_Source_Code_Deposit.pdf"],
            ],
            [22 * mm, 96 * mm, 62 * mm],
            styles,
            mono_cols={0, 2},
            pad_y=5.2,
        ),

        # ---------------- PAGE 3: Overview, Architecture & Core Modules ----------------
        PageBreak(),
        section_heading(styles, "Project Overview", "Core Engine + Test Interface"),
        info_card([
            Paragraph(
                "<b>Aven</b> is an interface-agnostic software engine for emergency-vehicle corridor scheduling and "
                "adaptive traffic-signal control. Signalized intersections are coordinated as exclusively locked "
                "resources using calm two-phase cycles (<b>NS / EW</b>), mandatory <b>AMBER</b> (3.0 s) and "
                "<b>ALL_RED</b> (1.2 s) clearance intervals, ETA-gated preemption, and a 97-parameter neural controller "
                "(<b>aven-SignalMLP-v1</b>). The bundled Next.js web application acts purely as an interactive "
                "visualization and testing interface.",
                styles["body"],
            ),
            Spacer(1, 4),
            Paragraph(
                "Original source code is authored by the project team; third-party dependencies and fonts remain "
                "excluded under <i>NOTICE.md</i>.",
                styles["small"],
            ),
        ], pad_x=12, pad_y=10, bg=SURFACE_ALT),

        Spacer(1, 10),
        section_heading(styles, "System Architecture"),
        make_architecture_drawing(),

        Spacer(1, 10),
        section_heading(styles, "Core Modules", "8 Files  ·  2,884 Lines"),
        card_table(
            ["Module", "Lines", "Responsibility"],
            [
                ["src/lib/simulation/graph.ts", "529", "Midtown road graph, off-road landmarks, binary min-heap Dijkstra"],
                ["src/lib/simulation/locks.ts", "503", "Isolation levels, wait-for DFS deadlock detection, rollback aging"],
                ["src/lib/simulation/signals.ts", "374", "Calm 2-phase (NS/EW) control, clearance phases, ETA preemption"],
                ["src/lib/simulation/vehicles.ts", "740", "Vehicle physics, yielding, rerouting, baseline toggle"],
                ["src/lib/simulation/benchmark.ts", "135", "Deterministic paired A/B runner at 20 Hz"],
                ["src/lib/simulation/model/signalPredictor.ts", "62", "Zero-dependency forward pass (6 → 12 tanh → 1)"],
                ["src/lib/simulation/model/signalModelData.ts", "176", "Exported scaler statistics and 97 trained weights"],
                ["ml/train_signal_model.py", "365", "Offline NumPy counterfactual rollout generator and trainer"],
            ],
            [74 * mm, 15 * mm, 91 * mm],
            styles,
            mono_cols={0, 1},
            pad_y=5.4,
        ),

        Spacer(1, 10),
        section_heading(styles, "Key Mechanisms"),
        three_card_row(styles, [
            ("Routing", "Procedural Midtown grid (7 avenues, 6 streets, Broadway, 18 off-road landmarks). Binary min-heap Dijkstra in O((V + E) log V) with excluded deadlocked nodes and live queue penalties (+45 per queued vehicle)."),
            ("Concurrency", "Prioritized write transactions (Ambulance P1, Fire P2, Police P3) supporting SERIALIZABLE (2-hop), REPEATABLE_READ (1-hop), and READ_COMMITTED with rollback aging: priority + min(rollbacks x 2, 4)."),
            ("Preemption", "Calm 2-phase cycles (10–24 s GREEN, 3.0 s AMBER, 1.2 s ALL_RED). Locked intersections hold armed until ETA <= queue-scaled lead time before firing OVERRIDE_GREEN."),
        ]),

        # ---------------- PAGE 4: Model, Benchmarks & Build Summary ----------------
        PageBreak(),
        section_heading(styles, "Adaptive Signal Model", "aven-SignalMLP-v1  ·  97 Parameters"),
        card_table(
            ["Controller", "MAE (s)", "RMSE (s)", "R²", "Mean Delay (veh-s)"],
            [
                ["Oracle (60 s optimum)", "—", "—", "—", f"{m['oracle_delay_veh_sec']:.2f}"],
                ["Fixed 15 s baseline", f"{m['fixed_15s']['mae_sec']:.3f}", f"{m['fixed_15s']['rmse_sec']:.3f}", f"{m['fixed_15s']['r2']:.4f}", f"{m['fixed_15s']['mean_cumulative_delay_veh_sec']:.2f}"],
                ["Rule-based linear", f"{m['rule_based']['mae_sec']:.3f}", f"{m['rule_based']['rmse_sec']:.3f}", f"{m['rule_based']['r2']:.4f}", f"{m['rule_based']['mean_cumulative_delay_veh_sec']:.2f}"],
                ["aven-SignalMLP-v1", f"{m['ml_adaptive']['mae_sec']:.3f}", f"{m['ml_adaptive']['rmse_sec']:.3f}", f"{m['ml_adaptive']['r2']:.4f}", f"{m['ml_adaptive']['mean_cumulative_delay_veh_sec']:.2f}"],
            ],
            [56 * mm, 26 * mm, 26 * mm, 24 * mm, 48 * mm],
            styles,
            mono_cols={1, 2, 3, 4},
            highlight_last=True,
            pad_y=6.2,
        ),
        Spacer(1, 5),
        info_card([
            Paragraph(
                f"Architecture: 6 → 12 (tanh) → 1 (97 parameters). Features: target queue, cross-queue total, cross-queue max, wait age, avenue flag, smoothed arrival rate. "
                f"Trained on 3,600 synthetic counterfactual 60 s rollouts (2,520 train / 540 val / 540 test, seed 42). "
                f"Held-out delay change: <b>-{m['delay_reduction_vs_rule_pct']:.2f}% vs rule</b>, "
                f"<b>-{m['delay_reduction_vs_fixed_pct']:.2f}% vs fixed 15 s</b>. Synthetic fluid-queue data, not field sensors.",
                styles["small"],
            ),
        ], pad_x=10, pad_y=6.5, bg=SURFACE),

        Spacer(1, 13),
        section_heading(styles, "Paired Corridor Benchmarks", "Seed 2027  ·  20 Hz"),
        make_benchmark_chart(),
        Spacer(1, 6),
        card_table(
            ["Route", "Baseline", "Aven", "Red Stops", "Time Saved"],
            [
                [f"{r} ({meta})", f"{bt:.1f} s", f"{at:.1f} s", f"{bs} → {ast}", f"{bt - at:.1f} s ({pct:.1f}%)"]
                for r, meta, bt, bs, at, ast, pct in BENCHMARKS
            ],
            [70 * mm, 24 * mm, 22 * mm, 24 * mm, 40 * mm],
            styles,
            mono_cols={1, 2, 3, 4},
            pad_y=6.0,
        ),

        Spacer(1, 13),
        section_heading(styles, "Verification Summary"),
        kpi_cards(styles, [
            ("18 / 18", "Unit tests passed"),
            ("0", "TypeScript errors"),
            ("0", "ESLint warnings"),
            ("Pass", "Production build"),
        ]),

        Spacer(1, 13),
        section_heading(styles, "Repository & Deposit Reference"),
        card_table(
            ["Item", "Reference"],
            [
                ["Official Diary No.", diary_no or "Pending"],
                ["Source Repository", "https://github.com/SyntaXPixel/aven"],
                ["Source Code Deposit", "aven_Source_Code_Deposit.pdf (Pages 1–10 & 36–45 of 45, unredacted)"],
                ["Third-Party Notices", "NOTICE.md (Next.js, React, Tailwind CSS, TypeScript, NumPy, ReportLab, Google Fonts)"],
            ],
            [52 * mm, 128 * mm],
            styles,
            bold_cols={0},
            pad_y=6.0,
        ),

        # ---------------- PAGE 5: Clean Signature Sheet ----------------
        PageBreak(),
        section_heading(
            styles,
            "Signatures",
            f"Diary No. {diary_no}" if diary_no else "",
        ),
        Spacer(1, 6),
        Table(
            [
                [
                    Paragraph(
                        f"<b>{escape(AUTHORS_PRIVATE[i][1])}</b><br/>"
                        f"<font size='7.0' color='#52525B'>{AUTHORS_PRIVATE[i][0]}  ·  "
                        f"{'Owner &amp; Author' if AUTHORS_PRIVATE[i][0] == PRIMARY_APPLICANT_ROLL else 'Collaborator'}</font><br/><br/><br/><br/><br/>"
                        "<font size='6.9' color='#71717A'>Signature: _____________________   Date: ___/___/2027</font>",
                        styles["td"],
                    )
                    for i in (row_start, row_start + 1)
                ]
                for row_start in (0, 2, 4)
            ],
            colWidths=[90 * mm, 90 * mm],
            rowHeights=[42 * mm, 42 * mm, 42 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.65, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.55, BORDER_SOFT),
                ("ROUNDEDCORNERS", [8, 8, 8, 8]),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]),
        ),
    ]

    doc.build(story, onFirstPage=make_chrome("Copyright Filing Dossier", total_pages), onLaterPages=make_chrome("Copyright Filing Dossier", total_pages))

    if has_annex:
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.append(str(body_path))
        writer.append(str(receipt_pdf))
        writer.append(str(eack_pdf))
        with out_path.open("wb") as fh:
            writer.write(fh)
        body_path.unlink(missing_ok=True)
    else:
        body_path.replace(out_path)


def main() -> None:
    ml = load_ml_report()
    n_files, n_lines, total_src_pages = build_source_deposit_pdf()
    build_form_xiv_draft_pdf()
    build_college_submission_dossier_pdf(ml)
    print(f"OK: deposit={n_files} core files, {n_lines} lines, {total_src_pages} total source pages")
    for p in sorted(DOCS.glob("*.pdf")):
        print(f"  {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
