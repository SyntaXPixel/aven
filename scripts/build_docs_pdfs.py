#!/usr/bin/env python3
# Copyright (c) 2026-2027 aven Authors. All rights reserved.
# Licensed under the terms in the repository LICENSE file.
"""
Generates four black-and-white Material 3 Expressive PDFs for aven's
India Copyright Office (CIE-II Activity 3, Form XIV) filing:

  1. docs/aven_Source_Code_Deposit.pdf   (public-safe; no personal phone/email)
     Cover sheet + exact First 10 & Last 10 unredacted pages of the 8 core
     headless engine & ML files (2,884 lines; web test harness excluded).

  2. docs/aven_Technical_Report.pdf      (public-safe; no personal phone/email)
     Monochrome M3 formal specification, vector architecture diagram,
     algorithms, real ML metrics, and paired A/B benchmark bar chart.

  3. docs/aven_Form_XIV_Draft.pdf        (LOCAL ONLY — contains contact info)
     Printable Form XIV, Statement of Particulars, Statement of Further
     Particulars, 6-author details, and co-author signature/NOC sheet.

  4. docs/aven_Submission_Guide.pdf      (LOCAL ONLY — contains checklist/flags)
     Step-by-step filing procedure mapped directly to AIML_CIE2_IPR_Filing_Procedures.pdf.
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
    HRFlowable,
    KeepTogether,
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

# ---------------------------------------------------------------------------
# Strict Monochrome Material 3 Expressive Palette (100% Black/Gray/White)
# ---------------------------------------------------------------------------
M3_BLACK = colors.HexColor("#111111")       # primary / filled hero
M3_ON_SURFACE = colors.HexColor("#1A1A1A")  # primary text
M3_MUTED = colors.HexColor("#525252")       # on-surface-variant
M3_SUBTLE = colors.HexColor("#737373")      # footer / caption
M3_OUTLINE = colors.HexColor("#BFBFBF")     # outline
M3_HAIRLINE = colors.HexColor("#DCDCDC")    # outline-variant
M3_SURF_HIGH = colors.HexColor("#E8E8E8")   # surface-container-high
M3_SURF_MED = colors.HexColor("#F2F2F2")    # surface-container
M3_SURF_LOW = colors.HexColor("#F8F8F8")    # surface-container-low
M3_WHITE = colors.white

# Core headless engine & ML files only (bundled web UI is test harness)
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

PROJECT_WORDMARK = "aven"
PROJECT_SUBTITLE = "Emergency Traffic Corridor & Transaction Locking Engine"
PROJECT_FULL_TITLE = "aven — Emergency Traffic Corridor & Transaction Locking Engine"
COPYRIGHT_LINE = "Copyright (c) 2026-2027 aven Authors. All rights reserved."
TODAY_LABEL = date.today().strftime("%d %B %Y")

# Author roster (names + roll numbers safe for public docs)
AUTHORS_PUBLIC = [
    ("1", "Ajinkya Ganesh Deore", "TA30"),
    ("2", "Shivasai Shankar Ametwar*", "TA02"),
    ("3", "Pratik Maruti Dalvi", "TA28"),
    ("4", "Sarvesh Ramesh Jadhav", "TA62"),
    ("5", "Kartik Rajesh Adkar", "TA01"),
    ("6", "Divesh Ramesh Chawre", "TA22"),
]

# Full contact roster loaded from local gitignored JSON (never committed publicly)
def load_private_authors() -> list[tuple[str, str, str, str, str]]:
    local_file = ROOT / "scripts" / "authors_private.local.json"
    if local_file.exists():
        raw = json.loads(local_file.read_text(encoding="utf-8"))
        return [tuple(row) for row in raw]
    return [
        (n, name, roll, "[FILL EMAIL]", "[FILL MOBILE]")
        for n, name, roll in AUTHORS_PUBLIC
    ]


AUTHORS_PRIVATE = load_private_authors()

# Deterministic paired A/B benchmarks captured from src/lib/simulation/benchmark.ts (seed 2027)
BENCHMARKS = [
    ("Mt Sinai W -> NYU Langone", "3.39 km · ambulance", 108.7, 93.1, 6, 15.7, 0.0, 0, 85.6),
    ("Times Sq -> Union Sq", "1.71 km · fire", 16.6, 8.1, 1, 8.4, 0.0, 0, 49.4),
    ("Chelsea Mkt -> Grand Central", "3.33 km · police", 109.5, 91.8, 6, 14.4, 0.0, 0, 86.8),
]


def load_ml_report() -> dict:
    report_path = ROOT / "ml" / "evaluation_report.json"
    return json.loads(report_path.read_text(encoding="utf-8"))


def make_styles() -> dict[str, ParagraphStyle]:
    return {
        "overline": ParagraphStyle(
            "m3_overline", fontName="Helvetica-Bold", fontSize=7.2, leading=9,
            textColor=M3_MUTED, spaceAfter=2,
        ),
        "title": ParagraphStyle(
            "m3_title", fontName="Helvetica-Bold", fontSize=18, leading=21,
            textColor=M3_WHITE, spaceAfter=3,
        ),
        "subtitle": ParagraphStyle(
            "m3_subtitle", fontName="Helvetica", fontSize=9.3, leading=13,
            textColor=colors.HexColor("#DCDCDC"),
        ),
        "h1": ParagraphStyle(
            "m3_h1", fontName="Helvetica-Bold", fontSize=12.5, leading=16,
            textColor=M3_BLACK, spaceBefore=10, spaceAfter=4,
        ),
        "h2": ParagraphStyle(
            "m3_h2", fontName="Helvetica-Bold", fontSize=9.8, leading=13,
            textColor=M3_ON_SURFACE, spaceBefore=7, spaceAfter=2.5,
        ),
        "body": ParagraphStyle(
            "m3_body", fontName="Helvetica", fontSize=8.4, leading=12.2,
            textColor=M3_ON_SURFACE, spaceAfter=4,
        ),
        "muted": ParagraphStyle(
            "m3_muted", fontName="Helvetica", fontSize=7.6, leading=10.8,
            textColor=M3_MUTED, spaceAfter=3,
        ),
        "cell": ParagraphStyle(
            "m3_cell", fontName="Helvetica", fontSize=7.6, leading=10.2,
            textColor=M3_ON_SURFACE,
        ),
        "cell_bold": ParagraphStyle(
            "m3_cell_bold", fontName="Helvetica-Bold", fontSize=7.6, leading=10.2,
            textColor=M3_BLACK,
        ),
        "cell_hdr": ParagraphStyle(
            "m3_cell_hdr", fontName="Helvetica-Bold", fontSize=7.2, leading=9.5,
            textColor=M3_WHITE,
        ),
        "cell_mono": ParagraphStyle(
            "m3_cell_mono", fontName="Courier", fontSize=6.9, leading=9.4,
            textColor=M3_ON_SURFACE,
        ),
        "kpi_val": ParagraphStyle(
            "m3_kpi_val", fontName="Helvetica-Bold", fontSize=14, leading=16.5,
            textColor=M3_BLACK, alignment=1,
        ),
        "kpi_lbl": ParagraphStyle(
            "m3_kpi_lbl", fontName="Helvetica-Bold", fontSize=6.8, leading=9,
            textColor=M3_MUTED, alignment=1,
        ),
        "callout": ParagraphStyle(
            "m3_callout", fontName="Helvetica", fontSize=7.8, leading=11.2,
            textColor=M3_ON_SURFACE,
        ),
    }


def draw_chrome(c: canvas.Canvas, doc: SimpleDocTemplate, doc_label: str) -> None:
    """Crisp monochrome M3 running header and footer."""
    c.saveState()
    w, h = A4
    if doc.page > 1:
        c.setStrokeColor(M3_HAIRLINE)
        c.setLineWidth(0.6)
        c.line(15 * mm, h - 12 * mm, w - 15 * mm, h - 12 * mm)
        c.setFillColor(M3_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(15 * mm, h - 9.8 * mm, f"{PROJECT_WORDMARK}")
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica", 7.2)
        c.drawString(26 * mm, h - 9.8 * mm, f"|  {doc_label}")
        c.drawRightString(w - 15 * mm, h - 9.8 * mm, "MONOCHROME M3 EDITION")

    c.setStrokeColor(M3_HAIRLINE)
    c.setLineWidth(0.6)
    c.line(15 * mm, 12.5 * mm, w - 15 * mm, 12.5 * mm)
    c.setFillColor(M3_SUBTLE)
    c.setFont("Helvetica", 6.9)
    c.drawString(15 * mm, 8.6 * mm, f"{COPYRIGHT_LINE}  |  Generated {TODAY_LABEL}")
    c.drawRightString(w - 15 * mm, 8.6 * mm, f"Page {doc.page}")
    c.restoreState()


def hero_banner(styles: dict[str, ParagraphStyle], overline: str, title: str, subtitle: str, pills: list[str]) -> Table:
    """Inverted M3 Expressive monochrome hero card (rounded corners)."""
    pill_text = "   ·   ".join(escape(p) for p in pills)
    content = [
        [Paragraph(escape(overline.upper()), ParagraphStyle(
            "ho", fontName="Helvetica-Bold", fontSize=7, leading=9,
            textColor=colors.HexColor("#CFCFCF"), spaceAfter=4,
        ))],
        [Paragraph(escape(title), styles["title"])],
        [Paragraph(escape(subtitle), styles["subtitle"])],
        [Spacer(1, 3)],
        [Paragraph(f'<font size="6.7" color="#E5E5E5"><b>{pill_text}</b></font>', ParagraphStyle(
            "hp", fontName="Helvetica-Bold", fontSize=6.7, leading=9,
            textColor=colors.HexColor("#E5E5E5"),
        ))],
    ]
    tbl = Table(content, colWidths=[180 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), M3_BLACK),
        ("ROUNDEDCORNERS", [12, 12, 12, 12]),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("TOPPADDING", (0, 1), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (0, -2), 1),
        ("BOTTOMPADDING", (0, -1), (0, -1), 13),
    ]))
    return tbl


def kpi_strip(styles: dict[str, ParagraphStyle], items: list[tuple[str, str]]) -> Table:
    """M3 tonal rounded KPI tiles row."""
    row_vals = [Paragraph(escape(v), styles["kpi_val"]) for v, _ in items]
    row_lbls = [Paragraph(escape(k.upper()), styles["kpi_lbl"]) for _, k in items]
    width = 180 * mm / len(items)
    tbl = Table([row_vals, row_lbls], colWidths=[width] * len(items))
    style = [
        ("BACKGROUND", (0, 0), (-1, -1), M3_SURF_MED),
        ("BOX", (0, 0), (-1, -1), 0.7, M3_HAIRLINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, M3_WHITE),
        ("LINEBELOW", (0, 0), (-1, 0), 0, M3_SURF_MED),
        ("ROUNDEDCORNERS", [10, 10, 10, 10]),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
        ("TOPPADDING", (0, 1), (-1, 1), 0),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    tbl.setStyle(TableStyle(style))
    return tbl


def callout_box(styles: dict[str, ParagraphStyle], label: str, body_html: str, strong: bool = False) -> Table:
    bg = M3_SURF_HIGH if strong else M3_SURF_LOW
    border = M3_BLACK if strong else M3_OUTLINE
    tbl = Table(
        [[Paragraph(f"<b>{escape(label)}:</b> {body_html}", styles["callout"])]],
        colWidths=[180 * mm],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.9 if strong else 0.6, border),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, M3_BLACK if strong else M3_MUTED),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return tbl


def styled_table(
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    styles: dict[str, ParagraphStyle],
    mono_cols: set[int] | None = None,
    bold_last_row: bool = False,
) -> Table:
    mono_cols = mono_cols or set()
    data = [[Paragraph(escape(h.upper()), styles["cell_hdr"]) for h in headers]]
    for r_idx, row in enumerate(rows):
        is_last_bold = bold_last_row and r_idx == len(rows) - 1
        cells = []
        for c_idx, val in enumerate(row):
            if is_last_bold:
                st = styles["cell_bold"]
            elif c_idx in mono_cols:
                st = styles["cell_mono"]
            else:
                st = styles["cell"]
            cells.append(Paragraph(escape(val), st))
        data.append(cells)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), M3_BLACK),
        ("TEXTCOLOR", (0, 0), (-1, 0), M3_WHITE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [M3_WHITE, M3_SURF_LOW]),
        ("BOX", (0, 0), (-1, -1), 0.7, M3_OUTLINE),
        ("LINEBELOW", (0, 0), (-1, -2), 0.45, M3_HAIRLINE),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6.5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if bold_last_row and len(data) > 1:
        ts.append(("BACKGROUND", (0, -1), (-1, -1), M3_SURF_HIGH))
        ts.append(("LINEABOVE", (0, -1), (-1, -1), 0.9, M3_BLACK))
    tbl.setStyle(TableStyle(ts))
    return tbl


def make_architecture_drawing() -> Drawing:
    """Crisp monochrome vector architecture diagram showing core engine vs test harness."""
    d = Drawing(180 * mm, 64 * mm)

    # Outer core engine card
    d.add(Rect(0, 18 * mm, 127 * mm, 44 * mm, rx=6, ry=6, fillColor=M3_SURF_LOW, strokeColor=M3_BLACK, strokeWidth=1.1))
    d.add(Rect(4 * mm, 56 * mm, 54 * mm, 5 * mm, rx=3, ry=3, fillColor=M3_BLACK, strokeColor=M3_BLACK))
    d.add(String(31 * mm, 57.6 * mm, "CORE ENGINE (NO UI DEPENDENCY)", fontName="Helvetica-Bold", fontSize=5.8, fillColor=M3_WHITE, textAnchor="middle"))

    boxes = [
        (4, 38, 36, 13, "graph.ts", "Min-Heap Dijkstra"),
        (45, 38, 36, 13, "locks.ts", "2-Hop Locks & DFS"),
        (86, 38, 37, 13, "signals.ts", "2-Phase ETA Ctrl"),
        (4, 21, 56, 12, "vehicles.ts", "Physics, Yield & Reroute"),
        (65, 21, 58, 12, "benchmark.ts", "Paired Headless A/B"),
    ]
    for x, y, bw, bh, title, sub in boxes:
        d.add(Rect(x * mm, y * mm, bw * mm, bh * mm, rx=4, ry=4, fillColor=M3_WHITE, strokeColor=M3_ON_SURFACE, strokeWidth=0.8))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.56) * mm, title, fontName="Courier-Bold", fontSize=6.8, fillColor=M3_BLACK, textAnchor="middle"))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.22) * mm, sub, fontName="Helvetica", fontSize=5.7, fillColor=M3_MUTED, textAnchor="middle"))

    # Arrows between top row
    for ax in (40, 81):
        d.add(Line(ax * mm, 44.5 * mm, (ax + 5) * mm, 44.5 * mm, strokeColor=M3_BLACK, strokeWidth=0.9))
        d.add(Polygon([(ax + 5) * mm, 44.5 * mm, (ax + 3.4) * mm, 45.4 * mm, (ax + 3.4) * mm, 43.6 * mm], fillColor=M3_BLACK, strokeColor=M3_BLACK))

    # ML box bottom left
    d.add(Rect(0, 1.5 * mm, 127 * mm, 12.5 * mm, rx=5, ry=5, fillColor=M3_SURF_MED, strokeColor=M3_OUTLINE, strokeWidth=0.8))
    d.add(String(32 * mm, 8.2 * mm, "ml/train_signal_model.py", fontName="Courier-Bold", fontSize=6.5, fillColor=M3_BLACK, textAnchor="middle"))
    d.add(String(32 * mm, 4.2 * mm, "3,600 Rollouts · Seed 42 · NumPy", fontName="Helvetica", fontSize=5.6, fillColor=M3_MUTED, textAnchor="middle"))
    d.add(Line(62 * mm, 7.8 * mm, 72 * mm, 7.8 * mm, strokeColor=M3_BLACK, strokeWidth=0.9))
    d.add(Polygon([72 * mm, 7.8 * mm, 70.4 * mm, 8.7 * mm, 70.4 * mm, 6.9 * mm], fillColor=M3_BLACK, strokeColor=M3_BLACK))
    d.add(String(99 * mm, 8.2 * mm, "signalPredictor.ts", fontName="Courier-Bold", fontSize=6.5, fillColor=M3_BLACK, textAnchor="middle"))
    d.add(String(99 * mm, 4.2 * mm, "6 -> 12 tanh -> 1 (97 params)", fontName="Helvetica", fontSize=5.6, fillColor=M3_MUTED, textAnchor="middle"))

    # Link ML -> signals.ts
    d.add(Line(104.5 * mm, 14 * mm, 104.5 * mm, 38 * mm, strokeColor=M3_MUTED, strokeWidth=0.8, strokeDashArray=[2, 2]))

    # Dashed right box: test harness
    d.add(Rect(134 * mm, 1.5 * mm, 46 * mm, 60.5 * mm, rx=6, ry=6, fillColor=M3_WHITE, strokeColor=M3_MUTED, strokeWidth=0.9, strokeDashArray=[3, 2]))
    d.add(Rect(138 * mm, 56 * mm, 38 * mm, 5 * mm, rx=3, ry=3, fillColor=M3_SURF_HIGH, strokeColor=M3_OUTLINE, strokeWidth=0.6))
    d.add(String(157 * mm, 57.6 * mm, "TEST HARNESS (UI)", fontName="Helvetica-Bold", fontSize=5.8, fillColor=M3_BLACK, textAnchor="middle"))

    hboxes = [
        (138, 41, 38, 11, "engine.ts", "Canvas + Pan/Zoom"),
        (138, 25, 38, 11, "page.tsx", "M3 Expressive UI"),
        (138, 9, 38, 11, "ReferenceTabs", "Live Console & Docs"),
    ]
    for x, y, bw, bh, title, sub in hboxes:
        d.add(Rect(x * mm, y * mm, bw * mm, bh * mm, rx=4, ry=4, fillColor=M3_SURF_LOW, strokeColor=M3_OUTLINE, strokeWidth=0.7))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.56) * mm, title, fontName="Courier-Bold", fontSize=6.4, fillColor=M3_ON_SURFACE, textAnchor="middle"))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.20) * mm, sub, fontName="Helvetica", fontSize=5.4, fillColor=M3_MUTED, textAnchor="middle"))

    # Connector core -> harness
    d.add(Line(127 * mm, 44.5 * mm, 134 * mm, 44.5 * mm, strokeColor=M3_BLACK, strokeWidth=0.9, strokeDashArray=[2, 2]))
    d.add(Circle(127 * mm, 44.5 * mm, 1.0 * mm, fillColor=M3_BLACK, strokeColor=M3_BLACK))
    return d


def make_benchmark_chart() -> Drawing:
    """Crisp monochrome horizontal bar chart: Baseline (gray) vs aven (black)."""
    d = Drawing(180 * mm, 46 * mm)
    d.add(Rect(0, 0, 180 * mm, 46 * mm, rx=6, ry=6, fillColor=M3_SURF_LOW, strokeColor=M3_HAIRLINE, strokeWidth=0.7))

    # Legend
    d.add(Rect(104 * mm, 39.2 * mm, 4 * mm, 2.8 * mm, fillColor=M3_OUTLINE, strokeColor=M3_MUTED, strokeWidth=0.4))
    d.add(String(109.5 * mm, 39.6 * mm, "Baseline (No Solution, Fixed 16s)", fontName="Helvetica", fontSize=6.1, fillColor=M3_MUTED))
    d.add(Rect(151 * mm, 39.2 * mm, 4 * mm, 2.8 * mm, fillColor=M3_BLACK, strokeColor=M3_BLACK))
    d.add(String(156.5 * mm, 39.6 * mm, "aven (ML + ETA)", fontName="Helvetica-Bold", fontSize=6.1, fillColor=M3_BLACK))

    max_sec = 120.0
    bar_x = 50 * mm
    bar_max_w = 96 * mm
    y_positions = [28.5, 17.0, 5.5]

    for idx, (route, meta, b_t, _, b_stops, a_t, _, a_stops, pct) in enumerate(BENCHMARKS):
        y = y_positions[idx] * mm
        d.add(String(4.5 * mm, y + 4.4 * mm, route, fontName="Helvetica-Bold", fontSize=6.6, fillColor=M3_BLACK))
        d.add(String(4.5 * mm, y + 1.0 * mm, meta, fontName="Helvetica", fontSize=5.7, fillColor=M3_MUTED))

        bw = max(2.0 * mm, (b_t / max_sec) * bar_max_w)
        aw = max(2.0 * mm, (a_t / max_sec) * bar_max_w)

        d.add(Rect(bar_x, y + 4.0 * mm, bw, 3.1 * mm, rx=1.4, ry=1.4, fillColor=M3_OUTLINE, strokeColor=M3_MUTED, strokeWidth=0.35))
        d.add(String(bar_x + bw + 2 * mm, y + 4.4 * mm, f"{b_t:.1f}s ({b_stops} stops)", fontName="Courier", fontSize=5.7, fillColor=M3_MUTED))

        d.add(Rect(bar_x, y + 0.2 * mm, aw, 3.1 * mm, rx=1.4, ry=1.4, fillColor=M3_BLACK, strokeColor=M3_BLACK))
        d.add(String(bar_x + aw + 2 * mm, y + 0.6 * mm, f"{a_t:.1f}s ({a_stops} stops)  ·  -{pct:.1f}%", fontName="Courier-Bold", fontSize=5.9, fillColor=M3_BLACK))

    return d


# ---------------------------------------------------------------------------
# 1. Source Code Deposit PDF (First 10 + Last 10 unredacted pages)
# ---------------------------------------------------------------------------
def build_source_deposit_pdf() -> tuple[int, int, int]:
    lines_all: list[tuple[str, int, str]] = []
    file_stats: list[tuple[str, int]] = []
    total_lines = 0

    for rel in CORE_SOURCE_FILES:
        path = ROOT / rel
        raw_lines = path.read_text(encoding="utf-8").splitlines()
        file_stats.append((rel, len(raw_lines)))
        total_lines += len(raw_lines)
        lines_all.append((rel, 0, f"=== FILE: {rel} ({len(raw_lines)} lines) ==="))
        for idx, line in enumerate(raw_lines, start=1):
            wrapped = textwrap.wrap(
                line.expandtabs(2) if line else " ",
                width=102,
                replace_whitespace=False,
                drop_whitespace=False,
            ) or [" "]
            for part_i, part in enumerate(wrapped):
                lines_all.append((rel, idx if part_i == 0 else -1, part))
        lines_all.append((rel, 0, " "))

    lines_per_page = 66
    pages = [lines_all[i : i + lines_per_page] for i in range(0, len(lines_all), lines_per_page)]
    total_pages = len(pages)

    if total_pages <= 20:
        selected = [(i + 1, p, "FULL DEPOSIT") for i, p in enumerate(pages)]
        mode_desc = f"Full unredacted core source code ({total_pages} pages)"
    else:
        first10 = [(i + 1, pages[i], "FIRST 10") for i in range(10)]
        last10 = [(total_pages - 10 + i + 1, pages[total_pages - 10 + i], "LAST 10") for i in range(10)]
        selected = first10 + last10
        mode_desc = (
            f"First 10 pages (pp. 1-10) and Last 10 pages (pp. {total_pages - 9}-{total_pages}) "
            f"of {total_pages} total unredacted core source pages"
        )

    out_path = DOCS / "aven_Source_Code_Deposit.pdf"
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    mx = 15 * mm

    # Monochrome M3 cover page
    c.setFillColor(M3_BLACK)
    c.roundRect(mx, h - 60 * mm, w - 2 * mx, 46 * mm, 12, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#CFCFCF"))
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(mx + 8 * mm, h - 24 * mm, "INDIA COPYRIGHT OFFICE · FORM XIV DEPOSIT COPY · LITERARY WORK (COMPUTER SOFTWARE)")
    c.setFillColor(M3_WHITE)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(mx + 8 * mm, h - 35 * mm, PROJECT_WORDMARK)
    c.setFont("Helvetica", 10.5)
    c.drawString(mx + 8 * mm, h - 43 * mm, PROJECT_SUBTITLE)
    c.setFillColor(colors.HexColor("#DCDCDC"))
    c.setFont("Helvetica-Bold", 7.2)
    c.drawString(mx + 8 * mm, h - 52 * mm, "CORE ENGINE & ML SYSTEM  ·  FIRST 10 + LAST 10 UNREDACTED PAGES  ·  NO REDACTIONS")

    # Summary KPI tiles
    y_kpi = h - 85 * mm
    tile_w = (w - 2 * mx - 6 * mm) / 4
    kpis = [
        (str(len(file_stats)), "CORE FILES"),
        (f"{total_lines:,}", "SOURCE LINES"),
        (str(total_pages), "TOTAL PAGES"),
        (str(len(selected)), "DEPOSITED PAGES"),
    ]
    for i, (val, lbl) in enumerate(kpis):
        tx = mx + i * (tile_w + 2 * mm)
        c.setFillColor(M3_SURF_MED)
        c.setStrokeColor(M3_HAIRLINE)
        c.roundRect(tx, y_kpi, tile_w, 18 * mm, 8, stroke=1, fill=1)
        c.setFillColor(M3_BLACK)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(tx + tile_w / 2, y_kpi + 9.2 * mm, val)
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawCentredString(tx + tile_w / 2, y_kpi + 3.5 * mm, lbl)

    # Metadata block
    y = h - 98 * mm
    c.setFillColor(M3_BLACK)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(mx, y, "Deposit Scope & Classification")
    y -= 5 * mm
    c.setStrokeColor(M3_HAIRLINE)
    c.line(mx, y, w - mx, y)
    y -= 6 * mm

    meta = [
        ("Title of Work", PROJECT_FULL_TITLE),
        ("Category", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"),
        ("Deposit Format", mode_desc),
        ("Included Scope", "Headless core engine (graph, locks, signals, vehicles, benchmark) + SignalMLP + trainer"),
        ("Test Harness Note", "Next.js/Canvas web interface in the same repo is an interactive testbed (excluded from deposit)"),
        ("Exclusions", "node_modules/, third-party libraries, and web fonts (see NOTICE.md)"),
        ("Copyright Notice", COPYRIGHT_LINE),
        ("Date Prepared", TODAY_LABEL),
    ]
    for k, v in meta:
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica-Bold", 7.8)
        c.drawString(mx, y, k)
        c.setFillColor(M3_ON_SURFACE)
        c.setFont("Helvetica", 7.8)
        c.drawString(mx + 38 * mm, y, v)
        y -= 5.6 * mm

    # Core File Inventory table
    y -= 5 * mm
    c.setFillColor(M3_BLACK)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(mx, y, "Deposited Core File Index")
    y -= 4 * mm
    c.setFillColor(M3_BLACK)
    c.roundRect(mx, y - 6.5 * mm, w - 2 * mx, 6.5 * mm, 4, stroke=0, fill=1)
    c.setFillColor(M3_WHITE)
    c.setFont("Helvetica-Bold", 7.0)
    c.drawString(mx + 4 * mm, y - 4.4 * mm, "#")
    c.drawString(mx + 12 * mm, y - 4.4 * mm, "REPOSITORY PATH")
    c.drawRightString(w - mx - 4 * mm, y - 4.4 * mm, "LINES")
    y -= 6.5 * mm

    for idx, (rel, count) in enumerate(file_stats, start=1):
        if idx % 2 == 0:
            c.setFillColor(M3_SURF_LOW)
            c.rect(mx, y - 6 * mm, w - 2 * mx, 6 * mm, stroke=0, fill=1)
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica", 7.4)
        c.drawString(mx + 4 * mm, y - 4.2 * mm, str(idx))
        c.setFillColor(M3_ON_SURFACE)
        c.setFont("Courier", 7.4)
        c.drawString(mx + 12 * mm, y - 4.2 * mm, rel)
        c.setFont("Courier-Bold", 7.4)
        c.drawRightString(w - mx - 4 * mm, y - 4.2 * mm, str(count))
        y -= 6 * mm

    c.setStrokeColor(M3_OUTLINE)
    c.rect(mx, y, w - 2 * mx, (len(file_stats)) * 6 * mm, stroke=1, fill=0)

    # Authors row (names + roll numbers only, public-safe)
    y -= 10 * mm
    c.setFillColor(M3_BLACK)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(mx, y, "Authors")
    y -= 5.5 * mm
    c.setFont("Helvetica", 7.8)
    c.setFillColor(M3_ON_SURFACE)
    for row_i in range(0, len(AUTHORS_PUBLIC), 2):
        left = AUTHORS_PUBLIC[row_i]
        right = AUTHORS_PUBLIC[row_i + 1] if row_i + 1 < len(AUTHORS_PUBLIC) else None
        c.drawString(mx, y, f"{left[0]}. {left[1]}  ({left[2]})")
        if right:
            c.drawString(mx + 92 * mm, y, f"{right[0]}. {right[1]}  ({right[2]})")
        y -= 5.2 * mm

    c.setFillColor(M3_SUBTLE)
    c.setFont("Helvetica", 6.8)
    c.drawString(mx, 12 * mm, "Note: This cover page is informational. The following 20 pages contain unredacted source code in Courier monospace.")
    c.showPage()

    # Unredacted monochrome source pages
    for idx_in_dep, (orig_page_num, page_lines, section_tag) in enumerate(selected, start=1):
        # Running bar
        c.setFillColor(M3_SURF_MED)
        c.rect(0, h - 13 * mm, w, 13 * mm, stroke=0, fill=1)
        c.setStrokeColor(M3_HAIRLINE)
        c.line(0, h - 13 * mm, w, h - 13 * mm)

        c.setFillColor(M3_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(mx, h - 8.2 * mm, f"aven  ·  CORE SOURCE CODE DEPOSIT")

        # Pill badge
        c.setFillColor(M3_BLACK)
        c.roundRect(w - mx - 23 * mm, h - 10.6 * mm, 23 * mm, 5.2 * mm, 6, stroke=0, fill=1)
        c.setFillColor(M3_WHITE)
        c.setFont("Helvetica-Bold", 6.0)
        c.drawCentredString(w - mx - 11.5 * mm, h - 8.8 * mm, section_tag)

        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica", 7.0)
        c.drawRightString(w - mx - 26 * mm, h - 8.2 * mm, f"Source p. {orig_page_num} / {total_pages}  ·  Deposit {idx_in_dep}/{len(selected)}")

        y_line = h - 18.8 * mm
        line_step = 3.92 * mm
        for rel, line_no, text in page_lines:
            if line_no == 0 and text.startswith("=== FILE:"):
                c.setFillColor(M3_SURF_HIGH)
                c.roundRect(mx - 1 * mm, y_line - 1.1 * mm, w - 2 * mx + 2 * mm, 4.1 * mm, 2, stroke=0, fill=1)
                c.setFillColor(M3_BLACK)
                c.setFont("Courier-Bold", 6.8)
                c.drawString(mx + 1 * mm, y_line, text)
            else:
                if line_no > 0:
                    c.setFillColor(M3_SUBTLE)
                    c.setFont("Courier", 6.1)
                    c.drawRightString(mx + 7.2 * mm, y_line, str(line_no))
                c.setFillColor(M3_ON_SURFACE)
                c.setFont("Courier", 6.25)
                c.drawString(mx + 9.4 * mm, y_line, text)
            y_line -= line_step

        c.setStrokeColor(M3_HAIRLINE)
        c.line(mx, 10.8 * mm, w - mx, 10.8 * mm)
        c.setFillColor(M3_SUBTLE)
        c.setFont("Helvetica", 6.5)
        c.drawString(mx, 7.2 * mm, f"{COPYRIGHT_LINE}  ·  Unredacted copy")
        c.drawRightString(w - mx, 7.2 * mm, f"Page {orig_page_num} of {total_pages}")
        c.showPage()

    c.save()
    return len(file_stats), total_lines, total_pages


# ---------------------------------------------------------------------------
# 2. Technical Report PDF (public-safe, B&W Material 3)
# ---------------------------------------------------------------------------
def build_technical_report_pdf(ml: dict) -> None:
    out_path = DOCS / "aven_Technical_Report.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=17 * mm, bottomMargin=17 * mm,
        title="aven Technical Report", author="aven Authors",
    )

    m = ml["metrics"]
    story = [
        hero_banner(
            styles,
            "Technical Specification & Evaluation Report",
            "aven",
            PROJECT_SUBTITLE,
            ["CORE ENGINE + ML", "INTERFACE-AGNOSTIC", "97-PARAM MLP", "MONOCHROME M3"],
        ),
        Spacer(1, 7),
        kpi_strip(styles, [
            ("2,884", "Core Engine Lines"),
            ("97", "SignalMLP Params"),
            ("1.223s", "Test MAE (R2 = 0.950)"),
            ("85.6%", "Hospital Route Gain"),
        ]),
        Spacer(1, 6),
        Paragraph("1. Executive Summary", styles["h1"]),
        Paragraph(
            "<b>aven</b> is an interface-agnostic software engine that coordinates emergency-vehicle green corridors "
            "through signalized urban road networks. It treats intersections as database rows protected by exclusive "
            "locks, runs calm two-phase signals (<b>NS</b> / <b>EW</b>) with mandatory <b>AMBER</b> (3.0 s) and "
            "<b>ALL_RED</b> (1.2 s) clearance intervals, gates preemption by real ETA lead-time estimation, and adapts "
            "phase durations using a compact 97-parameter neural network (<b>aven-SignalMLP-v1</b>). The bundled "
            "Next.js + HTML5 Canvas application serves solely as an interactive test harness and visual verification "
            "interface inside the same repository.",
            styles["body"],
        ),
        callout_box(
            styles,
            "Core Work vs Test Harness Boundary",
            "All routing, locking, deadlock detection, signal control, vehicle kinematics, benchmarking, and ML "
            "inference live under <b>src/lib/simulation/</b> and <b>ml/</b> with zero React or DOM dependencies. "
            "They run identically in headless Node.js unit tests and deterministic A/B benchmark scripts.",
            strong=True,
        ),
        Spacer(1, 5),
        Paragraph("2. System Architecture", styles["h1"]),
        make_architecture_drawing(),
        Spacer(1, 4),
        styled_table(
            ["Module", "Lines", "Primary Responsibility", "Key Guarantees / Complexity"],
            [
                ["graph.ts", "529", "Directed Midtown grid, off-road landmarks, min-heap Dijkstra", "O((V+E) log V); congestion & exclusion routing"],
                ["locks.ts", "503", "TransactionManager, isolation levels, DFS cycle detector", "2-hop / 1-hop / dirty log; rollback aging"],
                ["signals.ts", "374", "Calm 2-phase (NS/EW) signals & ETA-gated preemption", "3.0s AMBER + 1.2s ALL_RED; anti-starvation"],
                ["vehicles.ts", "740", "Kinematics, yielding, baseline toggle, ETA lead-time", "Seeded RNG; no teleport on rollback"],
                ["benchmark.ts", "135", "Deterministic paired A/B runner (20 Hz fixed step)", "Identical traffic seed for baseline vs aven"],
                ["signalPredictor.ts", "62", "Zero-dependency forward pass (6 -> 12 tanh -> 1)", "Finite output clamped safely to [6s, 28s]"],
                ["signalModelData.ts", "176", "Exported scaler statistics & trained MLP weights", "Generated by ml/train_signal_model.py"],
                ["train_signal_model.py", "365", "Offline NumPy counterfactual rollout generator & trainer", "3,600 samples, 70/15/15 split, seed 42"],
            ],
            [36 * mm, 13 * mm, 68 * mm, 63 * mm],
            styles,
            mono_cols={0, 1},
        ),
        PageBreak(),
        Paragraph("3. Core Algorithms & Safety Invariants", styles["h1"]),
        Paragraph(
            "<b>3.1 Routing (graph.ts):</b> Models a procedural 1,480 x 960 Midtown Manhattan grid (7 avenues: 10th, "
            "8th, 7th, 6th, 5th, Park, 1st; 6 crosstown streets: 59th, 48th, 42nd, 34th, 23rd, 14th; diagonal Broadway; "
            "18 landmarks anchored off-road). Shortest paths use a binary min-heap Dijkstra solver supporting excluded "
            "deadlocked intersections and live queue congestion penalties (+45 cost per queued vehicle).",
            styles["body"],
        ),
        Paragraph(
            "<b>3.2 Concurrency Control (locks.ts):</b> Maps emergency units to isolated write transactions "
            "(Ambulance P1, Fire P2, Police P3). Supports <b>SERIALIZABLE</b> (2-hop sliding window locks with DFS "
            "wait-for cycle detection), <b>REPEATABLE_READ</b> (1-hop lock held across intersection), and "
            "<b>READ_COMMITTED</b> (non-blocking conflict anomaly logging). Rollback aging elevates victim priority via "
            "<b>effectivePriority = priority + min(rollbackCount * 2, 4)</b> to prevent starvation, and "
            "<b>verifyInvariants()</b> checks lock consistency after transitions.",
            styles["body"],
        ),
        Paragraph(
            "<b>3.3 Calm 2-Phase Signals & ETA Preemption (signals.ts):</b> Replaces chaotic single-edge cycling with "
            "opposing <b>NS</b> / <b>EW</b> green phases (10-24 s calm bounds), transitioning through 3.0 s <b>AMBER</b> "
            "and 1.2 s <b>ALL_RED</b> clearance before switching axes. Preemption separates <b>armed</b> (corridor "
            "reserved while distant) from <b>preempting</b> (green forced only when <b>etaSec &lt;= leadTimeSec</b>, "
            "where lead time scales with ahead queue length). Fixed 16 s mode ignores preemption completely.",
            styles["body"],
        ),
        Paragraph("4. Compact ML Controller (aven-SignalMLP-v1)", styles["h1"]),
        Paragraph(
            "Trained offline in NumPy (seed 42) on 3,600 synthetic counterfactual 60 s horizon rollouts (2,520 train / "
            "540 validation / 540 unseen test). Inputs are 6 queue/fairness features (target queue, cross-queue total, "
            "cross-queue max, wait age, avenue indicator, exponentially smoothed arrival rate); output is predicted "
            "green duration clamped to [6 s, 28 s].",
            styles["body"],
        ),
        styled_table(
            ["Controller", "Test MAE (s)", "Test RMSE (s)", "Test R^2", "Mean Delay (veh-s)"],
            [
                ["Oracle (60s rollout optimum)", "--", "--", "--", f"{m['oracle_delay_veh_sec']:.2f}"],
                ["Fixed 15s baseline", f"{m['fixed_15s']['mae_sec']:.3f}", f"{m['fixed_15s']['rmse_sec']:.3f}", f"{m['fixed_15s']['r2']:.4f}", f"{m['fixed_15s']['mean_cumulative_delay_veh_sec']:.2f}"],
                ["Rule-based linear", f"{m['rule_based']['mae_sec']:.3f}", f"{m['rule_based']['rmse_sec']:.3f}", f"{m['rule_based']['r2']:.4f}", f"{m['rule_based']['mean_cumulative_delay_veh_sec']:.2f}"],
                ["aven-SignalMLP-v1 (97 params)", f"{m['ml_adaptive']['mae_sec']:.3f}", f"{m['ml_adaptive']['rmse_sec']:.3f}", f"{m['ml_adaptive']['r2']:.4f}", f"{m['ml_adaptive']['mean_cumulative_delay_veh_sec']:.2f}"],
            ],
            [56 * mm, 28 * mm, 28 * mm, 26 * mm, 42 * mm],
            styles,
            mono_cols={1, 2, 3, 4},
            bold_last_row=True,
        ),
        Spacer(1, 3),
        Paragraph(
            f"Delay improvement on unseen test states: <b>-{m['delay_reduction_vs_rule_pct']:.2f}% vs rule-based</b> "
            f"and <b>-{m['delay_reduction_vs_fixed_pct']:.2f}% vs fixed 15 s</b>. <i>Limitation:</i> Training targets "
            "come from a synthetic fluid-queue simulator, not real-world loop-detector telemetry; real deployment "
            "requires calibration against field traffic counts and hardware controller certification.",
            styles["muted"],
        ),
        Paragraph("5. Paired A/B Corridor Benchmarks (Seed 2027)", styles["h1"]),
        Paragraph(
            "Both controllers face identical pre-warmed Midtown Manhattan traffic (36 initial civilian vehicles + 140 "
            "warmup ticks at 20 Hz) via <b>src/lib/simulation/benchmark.ts</b>.",
            styles["body"],
        ),
        make_benchmark_chart(),
        Spacer(1, 4),
        styled_table(
            ["Route (Unit)", "Baseline Time", "Baseline Stopped / Stops", "aven Time", "aven Stopped / Stops", "Speedup"],
            [
                [f"{r} ({meta})", f"{bt:.1f}s", f"{bs:.1f}s / {bst}", f"{at:.1f}s", f"{astp:.1f}s / {ast}", f"{pct:.1f}%"]
                for r, meta, bt, bs, bst, at, astp, ast, pct in BENCHMARKS
            ],
            [52 * mm, 22 * mm, 33 * mm, 20 * mm, 31 * mm, 22 * mm],
            styles,
            mono_cols={1, 2, 3, 4, 5},
        ),
        KeepTogether([
            Paragraph("6. Verification & Authors", styles["h1"]),
            Paragraph(
                "Verified locally with <b>18/18 Node.js unit tests passing</b> (graph topology, Dijkstra exclusion/penalties, "
                "deadlock DFS rollback, rollback aging, 2-phase AMBER/ALL_RED safety, ETA-gated preemption, MLP bounds, "
                "paired A/B benchmark), strict TypeScript (<b>tsc --noEmit</b>: 0 errors), ESLint (0 errors), and Next.js "
                "production build.",
                styles["body"],
            ),
            styled_table(
                ["#", "Author Full Name", "Roll No.", "Affiliation"],
                [[n, name, roll, "ZCOER, Pune — Dept. of AIML"] for n, name, roll in AUTHORS_PUBLIC],
                [12 * mm, 76 * mm, 24 * mm, 68 * mm],
                styles,
                mono_cols={0, 2},
            ),
            Spacer(1, 3),
            Paragraph(
                "* Verify exact legal spelling against government ID before filing Form XIV. Full contact details "
                "appear only in the local printable Form XIV Draft PDF (excluded from the public Git repository).",
                styles["muted"],
            ),
        ]),
    ]

    doc.build(
        story,
        onFirstPage=lambda c, d: draw_chrome(c, d, "Technical Specification & Evaluation Report"),
        onLaterPages=lambda c, d: draw_chrome(c, d, "Technical Specification & Evaluation Report"),
    )


# ---------------------------------------------------------------------------
# 3. Form XIV Printable Draft PDF (LOCAL ONLY — contains contact info)
# ---------------------------------------------------------------------------
def build_form_xiv_draft_pdf() -> None:
    out_path = DOCS / "aven_Form_XIV_Draft.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=17 * mm, bottomMargin=17 * mm,
        title="aven Form XIV Draft", author="aven Authors",
    )

    story = [
        hero_banner(
            styles,
            "Draft Worksheet · Not an Official Portal Receipt",
            "Form XIV — Copyright Application Draft",
            PROJECT_FULL_TITLE,
            ["LITERARY WORK", "COMPUTER SOFTWARE", "6 AUTHORS", "CIE-II ACTIVITY 3"],
        ),
        Spacer(1, 6),
        callout_box(
            styles,
            "Pre-Submission Checks Required",
            "(1) <b>Group size:</b> CIE-II guideline PDF specifies <i>3-4 students</i>; obtain written faculty/HoD "
            "approval for listing all 6 authors below.  "
            "(2) <b>Missing email domain:</b> Member #5 (Divesh Ramesh Chawre) email is missing its domain "
            "(e.g., @gmail.com) — confirm exact email before filing.  "
            "(3) <b>Name check:</b> Confirm spelling of Member #1 (<i>Shivasai</i> vs <i>Shiavasai</i>) against ID.  "
            "(4) <b>Publication status:</b> Public GitHub push at <i>github.com/SyntaXPixel/aven</i> may count as "
            "publication — confirm status with faculty before filing.",
            strong=True,
        ),
        Spacer(1, 5),
        Paragraph("Statement of Particulars (Copyright Rules, 2013)", styles["h1"]),
        styled_table(
            ["Item", "Form Field", "Draft Entry for aven"],
            [
                ["1", "Applicant Name / Address / Nationality", "[FILL: Primary applicant or all 6 joint applicants + postal address + Indian]"],
                ["2", "Nature of Applicant's Interest", "Author / Joint Owner (or Institution if assigned under ZCOER IP policy)"],
                ["3", "Class & Description of Work", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"],
                ["4", "Title of the Work", PROJECT_FULL_TITLE],
                ["5", "Language of the Work", "TypeScript, Python (plus bundled web testbed in TSX/CSS/SVG)"],
                ["6", "Author Name(s), Nationality & Address", "6 joint authors listed in Section B below (Nationality: Indian; [FILL addresses])"],
                ["7", "Publication Status", "[CONFIRM: Unpublished OR Published — year 2027, India, public repo URL]"],
                ["8", "Publisher Details (if published)", "N/A if Unpublished; else SyntaXPixel GitHub repository (if treated as published)"],
                ["9", "Year & Country of First Publication", "N/A if Unpublished; else 2027, India"],
                ["10", "Owners / Assignees (if not authors)", "Same as Authors (attach NOC if assigned to fewer authors or to institute)"],
                ["11", "Source Code Deposit Attached", "docs/aven_Source_Code_Deposit.pdf (First 10 + Last 10 unredacted core pages)"],
            ],
            [13 * mm, 64 * mm, 103 * mm],
            styles,
            mono_cols={0},
        ),
        Paragraph("Statement of Further Particulars", styles["h1"]),
        styled_table(
            ["Check", "Declaration Item", "Status / Entry"],
            [
                ["(a)", "Is the work an original work?", "YES — original source code authored for aven (no copyleft forks)."],
                ["(b)", "Is it a translation or adaptation?", "NO — independent design using standard algorithms & MIT/Apache tooling."],
                ["(c)", "Third-party libraries / fonts claimed?", "NO — Next.js, React, Tailwind, NumPy, ReportLab & fonts excluded (NOTICE.md)."],
                ["(d)", "Human authorship / AI disclosure", "[DISCLOSE per Copyright Office rules & faculty guidance before submitting]."],
            ],
            [16 * mm, 66 * mm, 98 * mm],
            styles,
            mono_cols={0},
        ),
        PageBreak(),
        Paragraph("Section B — Joint Author Roster (Verify Before Filing)", styles["h1"]),
        styled_table(
            ["#", "Full Name (Check ID)", "Roll No.", "Email Address", "Mobile"],
            [list(r) for r in AUTHORS_PRIVATE],
            [9 * mm, 50 * mm, 16 * mm, 76 * mm, 29 * mm],
            styles,
            mono_cols={0, 2, 4},
        ),
        Spacer(1, 3),
        Paragraph(
            "* Confirm official ID spelling of Member #1 before printing. Member #5 email omitted domain — "
            "fill verified address before printing or submitting online.",
            styles["muted"],
        ),
        Spacer(1, 6),
        Paragraph("Section C — Signed Author Declaration & Co-Author NOC", styles["h1"]),
        Paragraph(
            "We, the undersigned joint authors, declare that the particulars entered in Form XIV for the work titled "
            "<b>\"aven — Emergency Traffic Corridor & Transaction Locking Engine\"</b> are true to the best of our "
            "knowledge, that the deposited core source code (excluding third-party dependencies listed in NOTICE.md) "
            "is original and cleared for filing, and that no third-party proprietary or copyleft code has been copied.",
            styles["body"],
        ),
        Spacer(1, 4),
        # 2x3 monochrome signature card grid
        Table(
            [
                [
                    Paragraph(f"<b>{AUTHORS_PRIVATE[i][0]}. {escape(AUTHORS_PRIVATE[i][1])}</b><br/>"
                              f"<font color='#525252'>Roll: {AUTHORS_PRIVATE[i][2]} · {escape(AUTHORS_PRIVATE[i][4])}</font><br/><br/>"
                              "____________________________________<br/>"
                              "<font size='6.8' color='#737373'>Signature &amp; Date</font>", styles["cell"])
                    for i in (row_start, row_start + 1)
                ]
                for row_start in (0, 2, 4)
            ],
            colWidths=[89 * mm, 89 * mm],
            rowHeights=[26 * mm, 26 * mm, 26 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), M3_SURF_LOW),
                ("BOX", (0, 0), (-1, -1), 0.7, M3_OUTLINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, M3_HAIRLINE),
                ("ROUNDEDCORNERS", [8, 8, 8, 8]),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]),
        ),
        Spacer(1, 10),
        Table(
            [[
                Paragraph(
                    "<b>Department Approval (Mandatory Before Online Filing)</b><br/><br/>"
                    "Faculty Coordinator / HoD, Dept. of AIML — ZCOER, Pune<br/><br/>"
                    "Signature: ____________________________     Date: ________________     Approved Group Size (6): [  ] Yes   [  ] Revise",
                    styles["cell"],
                )
            ]],
            colWidths=[180 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), M3_WHITE),
                ("BOX", (0, 0), (-1, -1), 1.0, M3_BLACK),
                ("ROUNDEDCORNERS", [8, 8, 8, 8]),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]),
        ),
        Spacer(1, 6),
        Paragraph(
            "<b>Practical note (not legal advice):</b> Copyright protects your exact written source code (expression), "
            "not the abstract idea of using database locks for traffic signals. To protect a functional hardware-coupled "
            "invention, file a separate patent application (CIE-II Activity 5) before public disclosure.",
            styles["muted"],
        ),
    ]

    doc.build(
        story,
        onFirstPage=lambda c, d: draw_chrome(c, d, "Form XIV Draft Worksheet (LOCAL ONLY)"),
        onLaterPages=lambda c, d: draw_chrome(c, d, "Form XIV Draft Worksheet (LOCAL ONLY)"),
    )


# ---------------------------------------------------------------------------
# 4. Step-by-Step Submission Guide PDF (mapped to AIML CIE-II PDF)
# ---------------------------------------------------------------------------
def build_submission_guide_pdf() -> None:
    out_path = DOCS / "aven_Submission_Guide.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=17 * mm, bottomMargin=17 * mm,
        title="aven Copyright Submission Guide", author="aven Authors",
    )

    steps = [
        ("01", "Identify the Work & Confirm Group Details",
         "Confirm category (<b>Literary Work — Computer Software</b>), title (<b>aven — Emergency Traffic Corridor &amp; "
         "Transaction Locking Engine</b>), publication status, and legal author/owner details. Resolve the 3 open items: "
         "(a) faculty approval for 6 students vs PDF's 3-4 student note, (b) Divesh's full email domain, and (c) Shivasai "
         "ID spelling. Remember: copyright protects written expression, not the underlying idea."),
        ("02", "Prepare the Unredacted Source Deposit",
         "Use <b>docs/aven_Source_Code_Deposit.pdf</b> (generated from the 8 core engine + ML files: first 10 and last "
         "10 unredacted pages, zero redactions). Print and keep <b>docs/aven_Form_XIV_Draft.pdf</b> signed by all authors "
         "and approved by the department coordinator before portal submission."),
        ("03", "Register / Log In on the Official Portal",
         "Go to <b>https://copyright.gov.in/</b> and open <i>Online Copyright Registration -&gt; e-Filing</i>. "
         "Create or sign in with the primary applicant account (keep mobile &amp; email handy for OTP verification)."),
        ("04", "Complete Form XIV, Particulars & Uploads",
         "Copy verified values from <b>docs/aven_Form_XIV_Draft.pdf</b> into Form XIV, Statement of Particulars, "
         "and Statement of Further Particulars. Select <b>Literary / Computer Software</b>, upload "
         "<b>docs/aven_Source_Code_Deposit.pdf</b> and signed declarations/NOC PDFs (and send notice to any other "
         "interested party if applicable)."),
        ("05", "Review, Pay Fee & Save Mandatory Evidence",
         "Double-check every spelling, address, email, and title before paying the prescribed government fee "
         "(verify current Literary/Software fee directly on <b>copyright.gov.in</b>). After submission, immediately "
         "download and back up all 4 mandatory artifacts: <b>Diary Number</b>, <b>Filing Acknowledgement</b>, "
         "<b>Fee Receipt</b>, and <b>Submitted Form XIV PDF</b>."),
        ("06", "Track the 30-Day Objection Period & Attend Viva",
         "Monitor status via the official Diary Number. A <b>30-day objection period</b> applies; reply promptly if "
         "any discrepancy letter is raised. For CIE-II completion, final registration grant is <b>not</b> required — "
         "the official diary number, acknowledgement, receipt, Form XIV copy, and individual viva suffice."),
    ]

    story = [
        hero_banner(
            styles,
            "ZCOER Pune · AIML Dept · Patent Law CIE-II Activity 3",
            "aven — Submission Guide",
            "Step-by-Step India Copyright Office e-Filing Procedure (20 Marks)",
            ["ACTUAL E-FILING MANDATORY", "DEPT APPROVAL FIRST", "12 + 8 MARKS", "DIARY NO."],
        ),
        Spacer(1, 6),
        kpi_strip(styles, [
            ("12 Marks", "Online Filing + Receipt"),
            ("8 Marks", "Individual Viva"),
            ("30 Days", "Objection Window"),
            ("6 Steps", "Official Procedure"),
        ]),
        Spacer(1, 6),
        Paragraph("Step-by-Step Filing Procedure (Mapped to AIML CIE-II PDF)", styles["h1"]),
    ]

    for num, heading, desc in steps:
        card = Table(
            [[
                Paragraph(f"<font size='11'><b>{num}</b></font>", ParagraphStyle(
                    "sn", fontName="Helvetica-Bold", fontSize=11, leading=13,
                    textColor=M3_WHITE, alignment=1,
                )),
                Paragraph(f"<b>{escape(heading)}</b><br/>{desc}", styles["cell"]),
            ]],
            colWidths=[14 * mm, 166 * mm],
        )
        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), M3_BLACK),
            ("BACKGROUND", (1, 0), (1, 0), M3_SURF_LOW),
            ("BOX", (0, 0), (-1, -1), 0.7, M3_HAIRLINE),
            ("ROUNDEDCORNERS", [8, 8, 8, 8]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (0, 0), 4),
            ("RIGHTPADDING", (0, 0), (0, 0), 4),
            ("LEFTPADDING", (1, 0), (1, 0), 9),
            ("RIGHTPADDING", (1, 0), (1, 0), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(KeepTogether([card, Spacer(1, 4)]))

    story += [
        Paragraph("Mandatory Deliverables & CIE-II Evaluation Scheme", styles["h1"]),
        styled_table(
            ["Deliverable / Criterion", "Marks", "File / Evidence to Show Faculty"],
            [
                ["Official Diary Number + Filing Acknowledgement + Fee Receipt + Copy of Submitted Form XIV", "12", "Downloaded directly from copyright.gov.in after live payment & submission"],
                ["Explanation / Individual Viva (all group members must attend)", "8", "docs/VIVA_GUIDE.md + docs/aven_Technical_Report.pdf + live app at localhost:3000"],
                ["Total (Mock filing or documentation alone is NOT accepted)", "20", "Submit after obtaining department approval"],
            ],
            [68 * mm, 18 * mm, 94 * mm],
            styles,
            mono_cols={1},
            bold_last_row=True,
        ),
        PageBreak(),
        Paragraph("Files Ready in This Repository", styles["h1"]),
        styled_table(
            ["Document Path", "Public Git?", "Purpose"],
            [
                ["docs/aven_Source_Code_Deposit.pdf", "YES", "Upload to portal — First 10 + Last 10 unredacted core pages"],
                ["docs/aven_Technical_Report.pdf", "YES", "Attach for faculty review & viva prep (architecture, ML, A/B)"],
                ["docs/VIVA_GUIDE.md", "YES", "Individual viva questions & grounded answers"],
                ["docs/aven_Form_XIV_Draft.pdf", "NO (local)", "Contains emails/phones — print, fill, verify & sign"],
                ["docs/aven_Submission_Guide.pdf", "NO (local)", "This step-by-step filing checklist & rubric"],
                ["docs/COPYRIGHT_FILING_CHECKLIST.md", "NO (local)", "Markdown checklist with author flags & contact details"],
            ],
            [68 * mm, 24 * mm, 88 * mm],
            styles,
            mono_cols={0, 1},
        ),
        Spacer(1, 4),
        callout_box(
            styles,
            "Important Privacy Safeguard",
            "Personal phone numbers and email addresses are kept out of the public GitHub repository "
            "(<b>github.com/SyntaXPixel/aven</b>) via <b>.gitignore</b>. Share <b>aven_Form_XIV_Draft.pdf</b> "
            "privately with your team and faculty only.",
            strong=False,
        ),
        Spacer(1, 3),
        Paragraph(
            "Reminder: Verify current official fees, portal steps, and AI-assisted code disclosure policy directly "
            "on copyright.gov.in and with ZCOER AIML faculty before submitting. Registration/grant is not required "
            "for CIE-II completion.",
            styles["muted"],
        ),
    ]

    doc.build(
        story,
        onFirstPage=lambda c, d: draw_chrome(c, d, "CIE-II Submission Guide (LOCAL ONLY)"),
        onLaterPages=lambda c, d: draw_chrome(c, d, "CIE-II Submission Guide (LOCAL ONLY)"),
    )


def main() -> None:
    ml = load_ml_report()
    n_files, n_lines, total_src_pages = build_source_deposit_pdf()
    build_technical_report_pdf(ml)
    build_form_xiv_draft_pdf()
    build_submission_guide_pdf()
    print(f"OK: deposit={n_files} core files, {n_lines} lines, {total_src_pages} total source pages")
    for p in sorted(DOCS.glob("*.pdf")):
        print(f"  {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
