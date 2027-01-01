#!/usr/bin/env python3
# Copyright (c) 2026-2027 aven Authors. All rights reserved.
# Licensed under the terms in the repository LICENSE file.
"""
Generates the three strictly required black-and-white Material 3 PDFs for
aven's ZCOER Pune AIML CIE-II Activity 3 (Copyright Filing, Form XIV):

  1. docs/aven_Source_Code_Deposit.pdf        (public-safe; upload to portal)
     Cover sheet + exact First 10 & Last 10 unredacted pages of the 8 core
     headless engine & ML files (2,884 lines; web UI testbed excluded).

  2. docs/aven_Form_XIV_Draft.pdf             (LOCAL ONLY — contains PII)
     Printable Form XIV, Statement of Particulars, Statement of Further
     Particulars, 6-author roster, and co-author signature / NOC sheet.

  3. docs/aven_College_Submission_Dossier.pdf (LOCAL ONLY — contains PII)
     Single college submission packet covering student details, fillable
     post-filing mandatory evidence record (Diary No., Ack, Receipt, Form XIV),
     project overview, vector architecture diagram, ML & A/B benchmarks,
     verification, and faculty evaluation/sign-off sheet.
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
# Strict Monochrome Material 3 Expressive Palette (100% Black / Gray / White)
# ---------------------------------------------------------------------------
M3_BLACK = colors.HexColor("#111111")
M3_ON_SURFACE = colors.HexColor("#1A1A1A")
M3_MUTED = colors.HexColor("#525252")
M3_SUBTLE = colors.HexColor("#737373")
M3_OUTLINE = colors.HexColor("#BFBFBF")
M3_HAIRLINE = colors.HexColor("#DCDCDC")
M3_SURF_HIGH = colors.HexColor("#E8E8E8")
M3_SURF_MED = colors.HexColor("#F2F2F2")
M3_SURF_LOW = colors.HexColor("#F8F8F8")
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

AUTHORS_PUBLIC = [
    ("1", "Ajinkya Ganesh Deore", "TA30"),
    ("2", "Shivasai Shankar Ametwar*", "TA02"),
    ("3", "Pratik Maruti Dalvi", "TA28"),
    ("4", "Sarvesh Ramesh Jadhav", "TA62"),
    ("5", "Kartik Rajesh Adkar", "TA01"),
    ("6", "Divesh Ramesh Chawre", "TA22"),
]


def load_private_authors() -> list[tuple[str, str, str, str, str]]:
    local_file = ROOT / "scripts" / "authors_private.local.json"
    if local_file.exists():
        raw = json.loads(local_file.read_text(encoding="utf-8"))
        return [tuple(row) for row in raw]
    return [(n, name, roll, "[FILL EMAIL]", "[FILL MOBILE]") for n, name, roll in AUTHORS_PUBLIC]


AUTHORS_PRIVATE = load_private_authors()

# Deterministic paired A/B benchmarks captured from src/lib/simulation/benchmark.ts (seed 2027)
BENCHMARKS = [
    ("Mt Sinai W -> NYU Langone", "3.39 km · ambulance", 108.7, 93.1, 6, 15.7, 0.0, 0, 85.6),
    ("Times Sq -> Union Sq", "1.71 km · fire", 16.6, 8.1, 1, 8.4, 0.0, 0, 49.4),
    ("Chelsea Mkt -> Grand Central", "3.33 km · police", 109.5, 91.8, 6, 14.4, 0.0, 0, 86.8),
]


def load_ml_report() -> dict:
    return json.loads((ROOT / "ml" / "evaluation_report.json").read_text(encoding="utf-8"))


def make_styles() -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle(
            "m3_title", fontName="Helvetica-Bold", fontSize=18, leading=21,
            textColor=M3_WHITE, spaceAfter=3,
        ),
        "subtitle": ParagraphStyle(
            "m3_subtitle", fontName="Helvetica", fontSize=9.3, leading=13,
            textColor=colors.HexColor("#DCDCDC"),
        ),
        "h1": ParagraphStyle(
            "m3_h1", fontName="Helvetica-Bold", fontSize=11.5, leading=14.5,
            textColor=M3_BLACK, spaceBefore=8, spaceAfter=3.5,
        ),
        "body": ParagraphStyle(
            "m3_body", fontName="Helvetica", fontSize=8.2, leading=11.8,
            textColor=M3_ON_SURFACE, spaceAfter=3.5,
        ),
        "muted": ParagraphStyle(
            "m3_muted", fontName="Helvetica", fontSize=7.3, leading=10.2,
            textColor=M3_MUTED, spaceAfter=2.5,
        ),
        "cell": ParagraphStyle(
            "m3_cell", fontName="Helvetica", fontSize=7.4, leading=10.0,
            textColor=M3_ON_SURFACE,
        ),
        "cell_bold": ParagraphStyle(
            "m3_cell_bold", fontName="Helvetica-Bold", fontSize=7.4, leading=10.0,
            textColor=M3_BLACK,
        ),
        "cell_hdr": ParagraphStyle(
            "m3_cell_hdr", fontName="Helvetica-Bold", fontSize=7.0, leading=9.2,
            textColor=M3_WHITE,
        ),
        "cell_mono": ParagraphStyle(
            "m3_cell_mono", fontName="Courier", fontSize=6.8, leading=9.3,
            textColor=M3_ON_SURFACE,
        ),
        "kpi_val": ParagraphStyle(
            "m3_kpi_val", fontName="Helvetica-Bold", fontSize=13.2, leading=15.5,
            textColor=M3_BLACK, alignment=1,
        ),
        "kpi_lbl": ParagraphStyle(
            "m3_kpi_lbl", fontName="Helvetica-Bold", fontSize=6.5, leading=8.5,
            textColor=M3_MUTED, alignment=1,
        ),
        "callout": ParagraphStyle(
            "m3_callout", fontName="Helvetica", fontSize=7.5, leading=10.8,
            textColor=M3_ON_SURFACE,
        ),
    }


def draw_chrome(c: canvas.Canvas, doc: SimpleDocTemplate, doc_label: str) -> None:
    c.saveState()
    w, h = A4
    if doc.page > 1:
        c.setStrokeColor(M3_HAIRLINE)
        c.setLineWidth(0.6)
        c.line(15 * mm, h - 12 * mm, w - 15 * mm, h - 12 * mm)
        c.setFillColor(M3_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(15 * mm, h - 9.8 * mm, PROJECT_WORDMARK)
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica", 7.2)
        c.drawString(26 * mm, h - 9.8 * mm, f"|  {doc_label}")
        c.drawRightString(w - 15 * mm, h - 9.8 * mm, "MONOCHROME M3 EDITION")

    c.setStrokeColor(M3_HAIRLINE)
    c.setLineWidth(0.6)
    c.line(15 * mm, 12.2 * mm, w - 15 * mm, 12.2 * mm)
    c.setFillColor(M3_SUBTLE)
    c.setFont("Helvetica", 6.8)
    c.drawString(15 * mm, 8.4 * mm, f"{COPYRIGHT_LINE}  |  Generated {TODAY_LABEL}")
    c.drawRightString(w - 15 * mm, 8.4 * mm, f"Page {doc.page}")
    c.restoreState()


def hero_banner(styles: dict[str, ParagraphStyle], overline: str, title: str, subtitle: str, pills: list[str]) -> Table:
    pill_text = "   ·   ".join(escape(p) for p in pills)
    content = [
        [Paragraph(escape(overline.upper()), ParagraphStyle(
            "ho", fontName="Helvetica-Bold", fontSize=6.8, leading=9,
            textColor=colors.HexColor("#CFCFCF"), spaceAfter=3,
        ))],
        [Paragraph(escape(title), styles["title"])],
        [Paragraph(escape(subtitle), styles["subtitle"])],
        [Spacer(1, 2)],
        [Paragraph(f"<b>{pill_text}</b>", ParagraphStyle(
            "hp", fontName="Helvetica-Bold", fontSize=6.5, leading=8.8,
            textColor=colors.HexColor("#E5E5E5"),
        ))],
    ]
    tbl = Table(content, colWidths=[180 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), M3_BLACK),
        ("ROUNDEDCORNERS", [12, 12, 12, 12]),
        ("LEFTPADDING", (0, 0), (-1, -1), 15),
        ("RIGHTPADDING", (0, 0), (-1, -1), 15),
        ("TOPPADDING", (0, 0), (0, 0), 12),
        ("TOPPADDING", (0, 1), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (0, -2), 1),
        ("BOTTOMPADDING", (0, -1), (0, -1), 11),
    ]))
    return tbl


def kpi_strip(styles: dict[str, ParagraphStyle], items: list[tuple[str, str]]) -> Table:
    row_vals = [Paragraph(escape(v), styles["kpi_val"]) for v, _ in items]
    row_lbls = [Paragraph(escape(k.upper()), styles["kpi_lbl"]) for _, k in items]
    width = 180 * mm / len(items)
    tbl = Table([row_vals, row_lbls], colWidths=[width] * len(items))
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), M3_SURF_MED),
        ("BOX", (0, 0), (-1, -1), 0.7, M3_HAIRLINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, M3_WHITE),
        ("ROUNDEDCORNERS", [10, 10, 10, 10]),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
        ("TOPPADDING", (0, 1), (-1, 1), 0),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return tbl


def callout_box(styles: dict[str, ParagraphStyle], label: str, body_html: str, strong: bool = False) -> Table:
    bg = M3_SURF_HIGH if strong else M3_SURF_LOW
    border = M3_BLACK if strong else M3_OUTLINE
    tbl = Table([[Paragraph(f"<b>{escape(label)}:</b> {body_html}", styles["callout"])]], colWidths=[180 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.9 if strong else 0.6, border),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, M3_BLACK if strong else M3_MUTED),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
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
            st = styles["cell_bold"] if is_last_bold else (styles["cell_mono"] if c_idx in mono_cols else styles["cell"])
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
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3.7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.7),
    ]
    if bold_last_row and len(data) > 1:
        ts.append(("BACKGROUND", (0, -1), (-1, -1), M3_SURF_HIGH))
        ts.append(("LINEABOVE", (0, -1), (-1, -1), 0.9, M3_BLACK))
    tbl.setStyle(TableStyle(ts))
    return tbl


def make_architecture_drawing() -> Drawing:
    d = Drawing(180 * mm, 62 * mm)
    d.add(Rect(0, 17 * mm, 127 * mm, 43 * mm, rx=6, ry=6, fillColor=M3_SURF_LOW, strokeColor=M3_BLACK, strokeWidth=1.1))
    d.add(Rect(4 * mm, 54 * mm, 54 * mm, 5 * mm, rx=3, ry=3, fillColor=M3_BLACK, strokeColor=M3_BLACK))
    d.add(String(31 * mm, 55.6 * mm, "CORE ENGINE (NO UI DEPENDENCY)", fontName="Helvetica-Bold", fontSize=5.8, fillColor=M3_WHITE, textAnchor="middle"))

    boxes = [
        (4, 37, 36, 13, "graph.ts", "Min-Heap Dijkstra"),
        (45, 37, 36, 13, "locks.ts", "2-Hop Locks & DFS"),
        (86, 37, 37, 13, "signals.ts", "2-Phase ETA Ctrl"),
        (4, 20, 56, 12, "vehicles.ts", "Physics, Yield & Reroute"),
        (65, 20, 58, 12, "benchmark.ts", "Paired Headless A/B"),
    ]
    for x, y, bw, bh, title, sub in boxes:
        d.add(Rect(x * mm, y * mm, bw * mm, bh * mm, rx=4, ry=4, fillColor=M3_WHITE, strokeColor=M3_ON_SURFACE, strokeWidth=0.8))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.56) * mm, title, fontName="Courier-Bold", fontSize=6.7, fillColor=M3_BLACK, textAnchor="middle"))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.22) * mm, sub, fontName="Helvetica", fontSize=5.6, fillColor=M3_MUTED, textAnchor="middle"))

    for ax in (40, 81):
        d.add(Line(ax * mm, 43.5 * mm, (ax + 5) * mm, 43.5 * mm, strokeColor=M3_BLACK, strokeWidth=0.9))
        d.add(Polygon([(ax + 5) * mm, 43.5 * mm, (ax + 3.4) * mm, 44.4 * mm, (ax + 3.4) * mm, 42.6 * mm], fillColor=M3_BLACK, strokeColor=M3_BLACK))

    d.add(Rect(0, 1.5 * mm, 127 * mm, 12 * mm, rx=5, ry=5, fillColor=M3_SURF_MED, strokeColor=M3_OUTLINE, strokeWidth=0.8))
    d.add(String(32 * mm, 8.0 * mm, "ml/train_signal_model.py", fontName="Courier-Bold", fontSize=6.4, fillColor=M3_BLACK, textAnchor="middle"))
    d.add(String(32 * mm, 4.1 * mm, "3,600 Rollouts · Seed 42 · NumPy", fontName="Helvetica", fontSize=5.5, fillColor=M3_MUTED, textAnchor="middle"))
    d.add(Line(62 * mm, 7.6 * mm, 72 * mm, 7.6 * mm, strokeColor=M3_BLACK, strokeWidth=0.9))
    d.add(Polygon([72 * mm, 7.6 * mm, 70.4 * mm, 8.5 * mm, 70.4 * mm, 6.7 * mm], fillColor=M3_BLACK, strokeColor=M3_BLACK))
    d.add(String(99 * mm, 8.0 * mm, "signalPredictor.ts", fontName="Courier-Bold", fontSize=6.4, fillColor=M3_BLACK, textAnchor="middle"))
    d.add(String(99 * mm, 4.1 * mm, "6 -> 12 tanh -> 1 (97 params)", fontName="Helvetica", fontSize=5.5, fillColor=M3_MUTED, textAnchor="middle"))
    d.add(Line(104.5 * mm, 13.5 * mm, 104.5 * mm, 37 * mm, strokeColor=M3_MUTED, strokeWidth=0.8, strokeDashArray=[2, 2]))

    d.add(Rect(134 * mm, 1.5 * mm, 46 * mm, 58.5 * mm, rx=6, ry=6, fillColor=M3_WHITE, strokeColor=M3_MUTED, strokeWidth=0.9, strokeDashArray=[3, 2]))
    d.add(Rect(138 * mm, 54 * mm, 38 * mm, 5 * mm, rx=3, ry=3, fillColor=M3_SURF_HIGH, strokeColor=M3_OUTLINE, strokeWidth=0.6))
    d.add(String(157 * mm, 55.6 * mm, "TEST HARNESS (UI)", fontName="Helvetica-Bold", fontSize=5.8, fillColor=M3_BLACK, textAnchor="middle"))

    for x, y, bw, bh, title, sub in [
        (138, 39, 38, 11, "engine.ts", "Canvas + Pan/Zoom"),
        (138, 23.5, 38, 11, "page.tsx", "M3 Expressive UI"),
        (138, 8, 38, 11, "ReferenceTabs", "Live Console & Docs"),
    ]:
        d.add(Rect(x * mm, y * mm, bw * mm, bh * mm, rx=4, ry=4, fillColor=M3_SURF_LOW, strokeColor=M3_OUTLINE, strokeWidth=0.7))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.56) * mm, title, fontName="Courier-Bold", fontSize=6.3, fillColor=M3_ON_SURFACE, textAnchor="middle"))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.20) * mm, sub, fontName="Helvetica", fontSize=5.4, fillColor=M3_MUTED, textAnchor="middle"))

    d.add(Line(127 * mm, 43.5 * mm, 134 * mm, 43.5 * mm, strokeColor=M3_BLACK, strokeWidth=0.9, strokeDashArray=[2, 2]))
    d.add(Circle(127 * mm, 43.5 * mm, 1.0 * mm, fillColor=M3_BLACK, strokeColor=M3_BLACK))
    return d


def make_benchmark_chart() -> Drawing:
    d = Drawing(180 * mm, 44 * mm)
    d.add(Rect(0, 0, 180 * mm, 44 * mm, rx=6, ry=6, fillColor=M3_SURF_LOW, strokeColor=M3_HAIRLINE, strokeWidth=0.7))
    d.add(Rect(102 * mm, 37.5 * mm, 4 * mm, 2.7 * mm, fillColor=M3_OUTLINE, strokeColor=M3_MUTED, strokeWidth=0.4))
    d.add(String(107.5 * mm, 37.9 * mm, "Baseline (No Solution, Fixed 16s)", fontName="Helvetica", fontSize=6.0, fillColor=M3_MUTED))
    d.add(Rect(150 * mm, 37.5 * mm, 4 * mm, 2.7 * mm, fillColor=M3_BLACK, strokeColor=M3_BLACK))
    d.add(String(155.5 * mm, 37.9 * mm, "aven (ML + ETA)", fontName="Helvetica-Bold", fontSize=6.0, fillColor=M3_BLACK))

    max_sec = 120.0
    bar_x = 50 * mm
    bar_max_w = 96 * mm
    for idx, (route, meta, b_t, _, b_stops, a_t, _, a_stops, pct) in enumerate(BENCHMARKS):
        y = [27.0, 16.0, 5.0][idx] * mm
        d.add(String(4.5 * mm, y + 4.3 * mm, route, fontName="Helvetica-Bold", fontSize=6.5, fillColor=M3_BLACK))
        d.add(String(4.5 * mm, y + 1.0 * mm, meta, fontName="Helvetica", fontSize=5.6, fillColor=M3_MUTED))
        bw = max(2.0 * mm, (b_t / max_sec) * bar_max_w)
        aw = max(2.0 * mm, (a_t / max_sec) * bar_max_w)
        d.add(Rect(bar_x, y + 3.9 * mm, bw, 3.0 * mm, rx=1.4, ry=1.4, fillColor=M3_OUTLINE, strokeColor=M3_MUTED, strokeWidth=0.35))
        d.add(String(bar_x + bw + 2 * mm, y + 4.3 * mm, f"{b_t:.1f}s ({b_stops} stops)", fontName="Courier", fontSize=5.6, fillColor=M3_MUTED))
        d.add(Rect(bar_x, y + 0.2 * mm, aw, 3.0 * mm, rx=1.4, ry=1.4, fillColor=M3_BLACK, strokeColor=M3_BLACK))
        d.add(String(bar_x + aw + 2 * mm, y + 0.6 * mm, f"{a_t:.1f}s ({a_stops} stops)  ·  -{pct:.1f}%", fontName="Courier-Bold", fontSize=5.8, fillColor=M3_BLACK))
    return d


# ---------------------------------------------------------------------------
# 1. Source Code Deposit PDF (First 10 + Last 10 unredacted core pages)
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
    if total_pages <= 20:
        selected = [(i + 1, p, "FULL DEPOSIT") for i, p in enumerate(pages)]
        mode_desc = f"Full unredacted core source code ({total_pages} pages)"
    else:
        selected = (
            [(i + 1, pages[i], "FIRST 10") for i in range(10)]
            + [(total_pages - 10 + i + 1, pages[total_pages - 10 + i], "LAST 10") for i in range(10)]
        )
        mode_desc = f"First 10 pages (pp. 1-10) and Last 10 pages (pp. {total_pages - 9}-{total_pages}) of {total_pages} total core pages"

    out_path = DOCS / "aven_Source_Code_Deposit.pdf"
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    mx = 15 * mm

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

    y_kpi = h - 85 * mm
    tile_w = (w - 2 * mx - 6 * mm) / 4
    for i, (val, lbl) in enumerate([
        (str(len(file_stats)), "CORE FILES"),
        (f"{total_lines:,}", "SOURCE LINES"),
        (str(total_pages), "TOTAL PAGES"),
        (str(len(selected)), "DEPOSITED PAGES"),
    ]):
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

    y = h - 98 * mm
    c.setFillColor(M3_BLACK)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(mx, y, "Deposit Scope & Classification")
    y -= 5 * mm
    c.setStrokeColor(M3_HAIRLINE)
    c.line(mx, y, w - mx, y)
    y -= 6 * mm
    for k, v in [
        ("Title of Work", PROJECT_FULL_TITLE),
        ("Category", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"),
        ("Deposit Format", mode_desc),
        ("Included Scope", "Headless core engine (graph, locks, signals, vehicles, benchmark) + SignalMLP + trainer"),
        ("Test Harness Note", "Next.js/Canvas web interface in the same repo is an interactive testbed (excluded from deposit)"),
        ("Exclusions", "node_modules/, third-party libraries, and web fonts (see NOTICE.md)"),
        ("Copyright Notice", COPYRIGHT_LINE),
        ("Date Prepared", TODAY_LABEL),
    ]:
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica-Bold", 7.8)
        c.drawString(mx, y, k)
        c.setFillColor(M3_ON_SURFACE)
        c.setFont("Helvetica", 7.8)
        c.drawString(mx + 38 * mm, y, v)
        y -= 5.6 * mm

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
    c.rect(mx, y, w - 2 * mx, len(file_stats) * 6 * mm, stroke=1, fill=0)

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

    for idx_in_dep, (orig_page_num, page_lines, section_tag) in enumerate(selected, start=1):
        c.setFillColor(M3_SURF_MED)
        c.rect(0, h - 13 * mm, w, 13 * mm, stroke=0, fill=1)
        c.setStrokeColor(M3_HAIRLINE)
        c.line(0, h - 13 * mm, w, h - 13 * mm)
        c.setFillColor(M3_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(mx, h - 8.2 * mm, "aven  ·  CORE SOURCE CODE DEPOSIT")
        c.setFillColor(M3_BLACK)
        c.roundRect(w - mx - 23 * mm, h - 10.6 * mm, 23 * mm, 5.2 * mm, 6, stroke=0, fill=1)
        c.setFillColor(M3_WHITE)
        c.setFont("Helvetica-Bold", 6.0)
        c.drawCentredString(w - mx - 11.5 * mm, h - 8.8 * mm, section_tag)
        c.setFillColor(M3_MUTED)
        c.setFont("Helvetica", 7.0)
        c.drawRightString(w - mx - 26 * mm, h - 8.2 * mm, f"Source p. {orig_page_num} / {total_pages}  ·  Deposit {idx_in_dep}/{len(selected)}")

        y_line = h - 18.8 * mm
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
            y_line -= 3.92 * mm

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
# 2. Form XIV Draft PDF (LOCAL ONLY — portal upload preparation)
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
            "<b>\"aven — Emergency Traffic Corridor &amp; Transaction Locking Engine\"</b> are true to the best of our "
            "knowledge, that the deposited core source code (excluding third-party dependencies listed in NOTICE.md) "
            "is original and cleared for filing, and that no third-party proprietary or copyleft code has been copied.",
            styles["body"],
        ),
        Spacer(1, 4),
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
# 3. Single College Submission Dossier PDF (LOCAL ONLY — post-filing evidence)
# ---------------------------------------------------------------------------
def build_college_submission_dossier_pdf(ml: dict) -> None:
    out_path = DOCS / "aven_College_Submission_Dossier.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=17 * mm, bottomMargin=17 * mm,
        title="aven College Submission Dossier", author="aven Authors",
    )
    m = ml["metrics"]

    story = [
        # ---------------- PAGE 1: Student Info & Mandatory Evidence ----------------
        hero_banner(
            styles,
            "ZCOER Pune · Dept. of AIML · Patent Law CIE-II · Activity 3 (Copyright Filing)",
            "aven — Submission Dossier",
            PROJECT_SUBTITLE,
            ["MANDATORY EVIDENCE PACKET", "FORM XIV", "6 AUTHORS", "20 MARKS (12 + 8)"],
        ),
        Spacer(1, 6),
        kpi_strip(styles, [
            ("20 Marks", "12 Filing + 8 Viva"),
            ("6 Members", "TA01–TA62 Roster*"),
            ("2,884", "Core Engine Lines"),
            ("85.6%", "Best Route Speedup"),
        ]),
        Spacer(1, 6),
        Paragraph("1. Student Group Details", styles["h1"]),
        styled_table(
            ["#", "Student Full Name", "Roll No.", "Email Address", "Mobile"],
            [list(r) for r in AUTHORS_PRIVATE],
            [8 * mm, 50 * mm, 16 * mm, 77 * mm, 29 * mm],
            styles,
            mono_cols={0, 2, 4},
        ),
        Paragraph(
            "* Confirm exact legal ID spelling of Member #1 and complete Member #5 email domain before final submission. "
            "Institute note: CIE-II guideline PDF specifies 3-4 students per group — obtain written faculty/HoD approval for 6 students.",
            styles["muted"],
        ),
        Spacer(1, 4),
        Paragraph("2. Work & Repository Identification", styles["h1"]),
        styled_table(
            ["Field", "Value"],
            [
                ["Title of Work", PROJECT_FULL_TITLE],
                ["Copyright Category", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"],
                ["Source Repository", "https://github.com/SyntaXPixel/aven  (PUBLIC — confirm publication status with faculty)"],
                ["Official Filing Portal", "https://copyright.gov.in/  (Online Copyright Registration -> e-Filing)"],
                ["Primary Source Scope", "8 headless core engine & ML files (2,884 lines); web UI bundled as test harness only"],
                ["Third-Party Exclusions", "Next.js, React, Tailwind CSS, TypeScript, NumPy, ReportLab, Google Fonts (see NOTICE.md)"],
            ],
            [44 * mm, 136 * mm],
            styles,
            mono_cols={0},
        ),
        Spacer(1, 4),
        Paragraph("3. Mandatory Post-Filing Evidence Record (Fill After e-Filing)", styles["h1"]),
        styled_table(
            ["Evidence Field", "Entry After Live Portal Submission (Write or Type)"],
            [
                ["Official Diary Number", "______________________________________________________________"],
                ["Date of Online Filing", "____ / ____ / 2027          Time: ____ : ____"],
                ["Filing Acknowledgement No.", "______________________________________________________________"],
                ["Fee Receipt No. & Amount", "Receipt #: __________________________   Amount (INR): ____________"],
                ["Publication Status Selected", "[  ] Unpublished        [  ] Published (2027, India, public GitHub URL)"],
                ["30-Day Objection End Date", "____ / ____ / 2027   (Monitor status on copyright.gov.in)"],
            ],
            [48 * mm, 132 * mm],
            styles,
        ),
        Spacer(1, 4),
        callout_box(
            styles,
            "Attach Behind This Dossier (Mandatory CIE-II Evidence)",
            "[  ] <b>Filing Acknowledgement PDF</b> &nbsp;&nbsp; "
            "[  ] <b>Fee Payment Receipt PDF</b> &nbsp;&nbsp; "
            "[  ] <b>Submitted Form XIV PDF</b><br/>"
            "[  ] <b>Source Code Deposit</b> (<i>docs/aven_Source_Code_Deposit.pdf</i> — First 10 + Last 10 unredacted core pages) &nbsp;&nbsp; "
            "[  ] <b>Signed Declaration / NOC</b> (<i>docs/aven_Form_XIV_Draft.pdf</i> p. 2)",
            strong=True,
        ),

        # ---------------- PAGE 2: Project Overview & Architecture ----------------
        PageBreak(),
        Paragraph("4. Project Overview", styles["h1"]),
        Paragraph(
            "<b>aven</b> is an interface-agnostic software engine for emergency-vehicle green-corridor scheduling and "
            "adaptive traffic-signal control. It maps signalized intersections to database rows guarded by exclusive "
            "locks, coordinates calm two-phase signals (<b>NS</b> / <b>EW</b>) with mandatory <b>AMBER</b> (3.0 s) and "
            "<b>ALL_RED</b> (1.2 s) clearance intervals, gates preemption by real ETA lead-time estimation, and predicts "
            "green durations with a compact 97-parameter MLP (<b>aven-SignalMLP-v1</b>). The bundled Next.js + HTML5 "
            "Canvas application is solely an interactive test harness to visualize and benchmark the core engine.",
            styles["body"],
        ),
        callout_box(
            styles,
            "Copyright Scope Summary (For Viva)",
            "Copyright protects our <b>exact written source code (expression)</b>, not the abstract idea of applying "
            "database locks to traffic lights. Protecting a functional hardware-coupled method requires a separate "
            "Patent (CIE-II Activity 5). Third-party packages and fonts are excluded via <i>NOTICE.md</i>.",
            strong=False,
        ),
        Spacer(1, 4),
        Paragraph("5. System Architecture (Core Engine vs Bundled Test Harness)", styles["h1"]),
        make_architecture_drawing(),
        Spacer(1, 2),
        Paragraph("6. Core Engine Modules (Deposited Unredacted Scope — 2,884 Lines)", styles["h1"]),
        styled_table(
            ["File Path", "Lines", "Responsibility", "Key Guarantee / Algorithm"],
            [
                ["src/lib/simulation/graph.ts", "529", "Procedural Midtown Manhattan road graph & landmarks", "Binary min-heap Dijkstra O((V+E) log V); congestion penalties"],
                ["src/lib/simulation/locks.ts", "503", "TransactionManager, isolation & cycle detection", "SERIALIZABLE (2-hop) / REPEATABLE_READ / READ_COMMITTED; rollback aging"],
                ["src/lib/simulation/signals.ts", "374", "Calm 2-phase (NS/EW) signal controller", "10-24s green, 3.0s AMBER, 1.2s ALL_RED; ETA-gated preemption"],
                ["src/lib/simulation/vehicles.ts", "740", "Vehicle physics, yielding, rerouting & lead-time", "Seeded RNG; Baseline vs aven toggle; zero teleport"],
                ["src/lib/simulation/benchmark.ts", "135", "Deterministic paired A/B runner (20 Hz)", "Identical warmed traffic for Baseline vs aven"],
                ["src/lib/simulation/model/signalPredictor.ts", "62", "Zero-dependency MLP forward pass", "6 -> 12 (tanh) -> 1; clamped safely to [6s, 28s]"],
                ["src/lib/simulation/model/signalModelData.ts", "176", "Exported scaler & 97 trained weights", "Auto-generated by ml/train_signal_model.py"],
                ["ml/train_signal_model.py", "365", "Offline NumPy counterfactual rollout trainer", "3,600 samples, 70/15/15 split, seed 42"],
            ],
            [69 * mm, 12 * mm, 46 * mm, 53 * mm],
            styles,
            mono_cols={0, 1},
        ),
        Spacer(1, 2),
        Paragraph("7. Key Algorithmic Mechanisms", styles["h1"]),
        Paragraph(
            "<b>Routing & Congestion Avoidance:</b> Models 7 avenues, 6 crosstown streets, diagonal Broadway, and 18 "
            "off-road landmarks (so pins never obstruct traffic). Excluded deadlocked intersections and live queue "
            "penalties (+45 cost per queued vehicle) trigger alternate-path rerouting.<br/>"
            "<b>Deadlock Prevention & Recovery:</b> Emergency units run as prioritized write transactions (Ambulance P1, "
            "Fire P2, Police P3). DFS checks the wait-for graph for mutual cycles, rolls back the lowest effective-priority "
            "unit, and applies rollback aging (<b>priority + min(rollbacks * 2, 4)</b>) to prevent starvation.<br/>"
            "<b>Calm ETA-Gated Preemption:</b> Distant locked intersections stay <b>armed</b> without disrupting cross "
            "traffic. <b>OVERRIDE_GREEN</b> fires only when <b>etaSec &lt;= leadTimeSec</b> (scaled to queue ahead).",
            styles["body"],
        ),

        # ---------------- PAGE 3: Results, Verification & Sign-Off ----------------
        PageBreak(),
        Paragraph("8. Tiny ML Model Results (aven-SignalMLP-v1)", styles["h1"]),
        Paragraph(
            "Trained offline in NumPy (seed 42) on 3,600 synthetic counterfactual 60 s horizon rollouts (2,520 train / "
            "540 validation / 540 unseen test) to minimize cumulative vehicle-seconds of delay with cross-traffic fairness.",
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
        Paragraph(
            f"Held-out gain: <b>-{m['delay_reduction_vs_rule_pct']:.2f}% delay vs rule-based</b> and "
            f"<b>-{m['delay_reduction_vs_fixed_pct']:.2f}% vs fixed 15 s</b>. <i>Limitation:</i> Synthetic fluid-queue "
            "training data, not field loop-detector telemetry.",
            styles["muted"],
        ),
        Spacer(1, 4),
        Paragraph("9. Paired A/B Corridor Benchmarks (Seed 2027)", styles["h1"]),
        Paragraph(
            "Both controllers run over identical pre-warmed Midtown Manhattan traffic (36 initial civilian vehicles, "
            "140 warmup ticks at 20 Hz) via <b>src/lib/simulation/benchmark.ts</b>.",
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
        Spacer(1, 4),
        Paragraph("10. Software Verification & 30-Day Filing Status", styles["h1"]),
        styled_table(
            ["Check", "Result", "Notes"],
            [
                ["Unit Tests (npm test)", "18 / 18 PASS", "Graph, locks, deadlock DFS, aging, 2-phase safety, ETA preemption, MLP, A/B benchmark"],
                ["Type Check (npm run typecheck)", "0 ERRORS", "Strict TypeScript validation (tsc --noEmit)"],
                ["Lint (npm run lint)", "0 ERRORS", "ESLint clean (0 errors, 0 warnings)"],
                ["Production Build (npm run build)", "PASS", "Next.js 16.2.6 Turbopack static prerender succeeded"],
                ["Copyright Grant Requirement", "NOT REQUIRED", "CIE-II requires official Diary No., Ack, Receipt, Form XIV & viva (30-day window tracked)"],
            ],
            [52 * mm, 26 * mm, 102 * mm],
            styles,
            mono_cols={1},
        ),
        Spacer(1, 2),
        Paragraph("11. Submission Declaration & CIE-II Evaluation Sign-Off", styles["h1"]),
        Table(
            [[
                Paragraph(
                    "<b>Student Group Representative</b><br/><br/>"
                    "Name: ______________________________ &nbsp;&nbsp; Roll No.: _________<br/><br/>"
                    "Signature: __________________________ &nbsp;&nbsp; Date: ____ / ____ / 2027",
                    styles["cell"],
                ),
                Paragraph(
                    "<b>Faculty Coordinator / HoD Evaluation (20 Marks)</b><br/><br/>"
                    "Filing &amp; Ack: <b>_____ / 12</b> &nbsp;&nbsp; Individual Viva: <b>_____ / 8</b> &nbsp;&nbsp; Total: <b>_____ / 20</b><br/><br/>"
                    "6-Student Approval: [  ] Yes [  ] No &nbsp;&nbsp; Sign: ___________________",
                    styles["cell"],
                ),
            ]],
            colWidths=[89 * mm, 91 * mm],
            rowHeights=[22 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), M3_SURF_LOW),
                ("BOX", (0, 0), (-1, -1), 1.0, M3_BLACK),
                ("INNERGRID", (0, 0), (-1, -1), 0.7, M3_OUTLINE),
                ("ROUNDEDCORNERS", [8, 8, 8, 8]),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]),
        ),
        Spacer(1, 2),
        Paragraph(
            "<b>Note:</b> This dossier is for internal college submission (contains student contact details; excluded from "
            "the public GitHub repository via .gitignore). Practical CIE-II filing packet, not formal legal advice.",
            styles["muted"],
        ),
    ]

    doc.build(
        story,
        onFirstPage=lambda c, d: draw_chrome(c, d, "College Submission Dossier (LOCAL ONLY)"),
        onLaterPages=lambda c, d: draw_chrome(c, d, "College Submission Dossier (LOCAL ONLY)"),
    )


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
