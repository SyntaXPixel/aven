#!/usr/bin/env python3
# Copyright (c) 2026-2027 aven Authors. All rights reserved.
# Licensed under the terms in the repository LICENSE file.
"""
Generates three minimal monochrome Material 3 submission PDFs for aven:

  1. docs/aven_Source_Code_Deposit.pdf        (public-safe; upload to portal)
  2. docs/aven_Form_XIV_Draft.pdf             (local-only; contains contact info)
  3. docs/aven_College_Submission_Dossier.pdf (local-only; final college packet)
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

# Quiet monochrome print palette (white canvas, crisp ink, hairline rules)
INK = colors.HexColor("#111111")
TEXT = colors.HexColor("#242424")
MUTED = colors.HexColor("#666666")
LIGHT = colors.HexColor("#949494")
RULE = colors.HexColor("#DCDCDC")
RULE_SOFT = colors.HexColor("#EAEAEA")
TINT = colors.HexColor("#F5F5F5")
TINT_ALT = colors.HexColor("#FAFAFA")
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
COPYRIGHT = "Copyright (c) 2026-2027 Aven Authors"
TODAY = date.today().strftime("%d %B %Y")
MARGIN = 18 * mm
CONTENT_W = A4[0] - 2 * MARGIN  # 174 mm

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
        cleaned = []
        for row in rows:
            # Strip any footnote asterisks for clean final-submission typography
            name = str(row[1]).replace("*", "").strip()
            roll = str(row[2]).strip()
            email = str(row[3]).strip()
            mobile = str(row[4]).strip()
            cleaned.append((roll, name, email, mobile))
        return sorted(cleaned, key=lambda item: item[0])
    return [(roll, name, "", "") for roll, name in AUTHORS_PUBLIC]


AUTHORS_PRIVATE = load_private_authors()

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
            "eyebrow", fontName="Helvetica", fontSize=8.0, leading=11,
            textColor=MUTED, spaceAfter=4,
        ),
        "wordmark": ParagraphStyle(
            "wordmark", fontName="Helvetica-Bold", fontSize=30, leading=33,
            textColor=INK, spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", fontName="Helvetica", fontSize=11.0, leading=15,
            textColor=TEXT, spaceAfter=2,
        ),
        "section": ParagraphStyle(
            "section", fontName="Helvetica-Bold", fontSize=9.0, leading=12,
            textColor=INK, spaceBefore=14, spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica", fontSize=8.8, leading=13.5,
            textColor=TEXT, spaceAfter=5,
        ),
        "caption": ParagraphStyle(
            "caption", fontName="Helvetica", fontSize=7.4, leading=10.5,
            textColor=MUTED, spaceAfter=3,
        ),
        "th": ParagraphStyle(
            "th", fontName="Helvetica-Bold", fontSize=6.8, leading=9,
            textColor=MUTED,
        ),
        "td": ParagraphStyle(
            "td", fontName="Helvetica", fontSize=8.0, leading=11.2,
            textColor=TEXT,
        ),
        "td_bold": ParagraphStyle(
            "td_bold", fontName="Helvetica-Bold", fontSize=8.0, leading=11.2,
            textColor=INK,
        ),
        "td_mono": ParagraphStyle(
            "td_mono", fontName="Courier", fontSize=7.2, leading=10.2,
            textColor=TEXT,
        ),
        "stat_val": ParagraphStyle(
            "stat_val", fontName="Helvetica-Bold", fontSize=15.0, leading=18,
            textColor=INK,
        ),
        "stat_lbl": ParagraphStyle(
            "stat_lbl", fontName="Helvetica", fontSize=7.0, leading=9.5,
            textColor=MUTED,
        ),
    }


def make_chrome(doc_label: str, total_pages: int | None = None):
    def _draw(c: canvas.Canvas, doc: SimpleDocTemplate) -> None:
        c.saveState()
        w, h = A4
        if doc.page > 1:
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 7.8)
            c.drawString(MARGIN, h - 12 * mm, TITLE)
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 7.2)
            c.drawRightString(w - MARGIN, h - 12 * mm, doc_label)
            c.setStrokeColor(RULE_SOFT)
            c.setLineWidth(0.5)
            c.line(MARGIN, h - 14.5 * mm, w - MARGIN, h - 14.5 * mm)

        c.setStrokeColor(RULE_SOFT)
        c.setLineWidth(0.5)
        c.line(MARGIN, 14 * mm, w - MARGIN, 14 * mm)
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 6.9)
        c.drawString(MARGIN, 9.8 * mm, f"{COPYRIGHT}  ·  {TODAY}")
        pg = f"{doc.page} / {total_pages}" if total_pages else f"{doc.page}"
        c.drawRightString(w - MARGIN, 9.8 * mm, pg)
        c.restoreState()

    return _draw


def rule(space_before: float = 0, space_after: float = 4, color=RULE, thickness: float = 0.6) -> HRFlowable:
    return HRFlowable(
        width="100%", thickness=thickness, color=color,
        spaceBefore=space_before, spaceAfter=space_after,
    )


def stat_row(styles: dict[str, ParagraphStyle], items: list[tuple[str, str]]) -> Table:
    col_w = CONTENT_W / len(items)
    tbl = Table(
        [
            [Paragraph(escape(v), styles["stat_val"]) for v, _ in items],
            [Paragraph(escape(k), styles["stat_lbl"]) for _, k in items],
        ],
        colWidths=[col_w] * len(items),
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT_ALT),
        ("BOX", (0, 0), (-1, -1), 0.5, RULE_SOFT),
        ("LINEBEFORE", (1, 0), (-1, -1), 0.5, RULE_SOFT),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
        ("TOPPADDING", (0, 1), (-1, 1), 0),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
    ]))
    return tbl


def clean_table(
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    styles: dict[str, ParagraphStyle],
    mono_cols: set[int] | None = None,
    bold_cols: set[int] | None = None,
    bold_last_row: bool = False,
    pad_y: float = 5.4,
) -> Table:
    mono_cols = mono_cols or set()
    bold_cols = bold_cols or set()
    data = [[Paragraph(escape(h.upper()), styles["th"]) for h in headers]]
    for r_i, row in enumerate(rows):
        last_bold = bold_last_row and r_i == len(rows) - 1
        cells = []
        for c_i, val in enumerate(row):
            if last_bold:
                st = styles["td_bold"]
            elif c_i in mono_cols:
                st = styles["td_mono"]
            elif c_i in bold_cols:
                st = styles["td_bold"]
            else:
                st = styles["td"]
            cells.append(Paragraph(escape(val), st))
        data.append(cells)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    ts = [
        ("LINEBELOW", (0, 0), (-1, 0), 0.85, INK),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE_SOFT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 2),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
        ("TOPPADDING", (0, 1), (-1, -1), pad_y),
        ("BOTTOMPADDING", (0, 1), (-1, -1), pad_y),
    ]
    if bold_last_row and len(data) > 1:
        ts.append(("BACKGROUND", (0, -1), (-1, -1), TINT))
        ts.append(("LINEABOVE", (0, -1), (-1, -1), 0.5, RULE))
    tbl.setStyle(TableStyle(ts))
    return tbl


def make_architecture_drawing() -> Drawing:
    """Airy, minimal monochrome vector diagram (174 x 60 mm)."""
    d = Drawing(CONTENT_W, 60 * mm)

    # Core engine frame
    d.add(Rect(0, 17 * mm, 122 * mm, 41 * mm, rx=8, ry=8, fillColor=TINT_ALT, strokeColor=INK, strokeWidth=0.75))
    d.add(String(5 * mm, 53.3 * mm, "CORE ENGINE", fontName="Helvetica-Bold", fontSize=6.2, fillColor=INK))
    d.add(String(24 * mm, 53.3 * mm, "·  headless, zero UI dependency", fontName="Helvetica", fontSize=5.8, fillColor=MUTED))

    nodes = [
        (5, 36, 34, 13, "graph.ts", "Min-heap Dijkstra"),
        (44, 36, 34, 13, "locks.ts", "2-hop locks & DFS"),
        (83, 36, 34, 13, "signals.ts", "2-phase ETA control"),
        (5, 20.5, 53.5, 11.5, "vehicles.ts", "Physics, yield & reroute"),
        (63.5, 20.5, 53.5, 11.5, "benchmark.ts", "Paired A/B runner"),
    ]
    for x, y, bw, bh, title, sub in nodes:
        d.add(Rect(x * mm, y * mm, bw * mm, bh * mm, rx=5, ry=5, fillColor=WHITE, strokeColor=RULE, strokeWidth=0.6))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.56) * mm, title, fontName="Courier-Bold", fontSize=6.6, fillColor=INK, textAnchor="middle"))
        d.add(String((x + bw / 2) * mm, (y + bh * 0.22) * mm, sub, fontName="Helvetica", fontSize=5.4, fillColor=MUTED, textAnchor="middle"))

    for ax in (39, 78):
        d.add(Line(ax * mm, 42.5 * mm, (ax + 5) * mm, 42.5 * mm, strokeColor=INK, strokeWidth=0.7))
        d.add(Polygon([(ax + 5) * mm, 42.5 * mm, (ax + 3.6) * mm, 43.3 * mm, (ax + 3.6) * mm, 41.7 * mm], fillColor=INK, strokeColor=INK))

    # ML pipeline bar
    d.add(Rect(0, 1.5 * mm, 122 * mm, 12 * mm, rx=6, ry=6, fillColor=TINT, strokeColor=RULE, strokeWidth=0.6))
    d.add(String(31 * mm, 8.1 * mm, "ml/train_signal_model.py", fontName="Courier-Bold", fontSize=6.3, fillColor=INK, textAnchor="middle"))
    d.add(String(31 * mm, 4.1 * mm, "3,600 rollouts · NumPy", fontName="Helvetica", fontSize=5.3, fillColor=MUTED, textAnchor="middle"))
    d.add(Line(60 * mm, 7.5 * mm, 70 * mm, 7.5 * mm, strokeColor=INK, strokeWidth=0.7))
    d.add(Polygon([70 * mm, 7.5 * mm, 68.6 * mm, 8.3 * mm, 68.6 * mm, 6.7 * mm], fillColor=INK, strokeColor=INK))
    d.add(String(96 * mm, 8.1 * mm, "signalPredictor.ts", fontName="Courier-Bold", fontSize=6.3, fillColor=INK, textAnchor="middle"))
    d.add(String(96 * mm, 4.1 * mm, "6 → 12 tanh → 1 (97 params)", fontName="Helvetica", fontSize=5.3, fillColor=MUTED, textAnchor="middle"))
    d.add(Line(100 * mm, 13.5 * mm, 100 * mm, 36 * mm, strokeColor=LIGHT, strokeWidth=0.65, strokeDashArray=[2, 2]))

    # Web interface harness
    d.add(Rect(129 * mm, 1.5 * mm, 45 * mm, 56.5 * mm, rx=8, ry=8, fillColor=WHITE, strokeColor=RULE, strokeWidth=0.7, strokeDashArray=[3, 2]))
    d.add(String(134 * mm, 53.3 * mm, "WEB INTERFACE", fontName="Helvetica-Bold", fontSize=6.0, fillColor=MUTED))

    for y, title, sub in [
        (38, "engine.ts", "Canvas renderer"),
        (23, "page.tsx", "Control shell"),
        (8, "ReferenceTabs", "Console & specs"),
    ]:
        d.add(Rect(134 * mm, y * mm, 35 * mm, 11 * mm, rx=5, ry=5, fillColor=TINT_ALT, strokeColor=RULE_SOFT, strokeWidth=0.6))
        d.add(String(151.5 * mm, (y + 6.2) * mm, title, fontName="Courier", fontSize=6.2, fillColor=TEXT, textAnchor="middle"))
        d.add(String(151.5 * mm, (y + 2.3) * mm, sub, fontName="Helvetica", fontSize=5.2, fillColor=MUTED, textAnchor="middle"))

    d.add(Line(122 * mm, 42.5 * mm, 129 * mm, 42.5 * mm, strokeColor=INK, strokeWidth=0.7, strokeDashArray=[2, 2]))
    d.add(Circle(122 * mm, 42.5 * mm, 0.9 * mm, fillColor=INK, strokeColor=INK))
    return d


def make_benchmark_chart() -> Drawing:
    """Minimal borderless horizontal bar chart (174 x 42 mm)."""
    d = Drawing(CONTENT_W, 42 * mm)

    # Subtle legend top right
    d.add(Rect(102 * mm, 37.5 * mm, 5 * mm, 2.2 * mm, rx=1, ry=1, fillColor=colors.HexColor("#CFCFCF"), strokeColor=colors.HexColor("#CFCFCF")))
    d.add(String(109 * mm, 37.6 * mm, "Baseline (fixed 16s)", fontName="Helvetica", fontSize=5.9, fillColor=MUTED))
    d.add(Rect(142 * mm, 37.5 * mm, 5 * mm, 2.2 * mm, rx=1, ry=1, fillColor=INK, strokeColor=INK))
    d.add(String(149 * mm, 37.6 * mm, "Aven (ML + ETA)", fontName="Helvetica-Bold", fontSize=5.9, fillColor=INK))

    bar_x = 50 * mm
    bar_max = 94 * mm
    max_sec = 120.0
    for idx, (route, meta, bt, bs, at, ast, pct) in enumerate(BENCHMARKS):
        y = [25.0, 14.0, 3.0][idx] * mm
        if idx > 0:
            d.add(Line(0, (y + 9.4 * mm), CONTENT_W, (y + 9.4 * mm), strokeColor=RULE_SOFT, strokeWidth=0.4))
        d.add(String(0, y + 4.4 * mm, route, fontName="Helvetica-Bold", fontSize=6.8, fillColor=INK))
        d.add(String(0, y + 1.0 * mm, meta, fontName="Helvetica", fontSize=5.6, fillColor=MUTED))

        bw = max(2.0 * mm, (bt / max_sec) * bar_max)
        aw = max(2.0 * mm, (at / max_sec) * bar_max)
        d.add(Rect(bar_x, y + 4.2 * mm, bw, 2.5 * mm, rx=1.2, ry=1.2, fillColor=colors.HexColor("#CFCFCF"), strokeColor=colors.HexColor("#CFCFCF")))
        d.add(String(bar_x + bw + 2.2 * mm, y + 4.4 * mm, f"{bt:.1f}s ({bs} stops)", fontName="Courier", fontSize=5.7, fillColor=MUTED))

        d.add(Rect(bar_x, y + 0.7 * mm, aw, 2.5 * mm, rx=1.2, ry=1.2, fillColor=INK, strokeColor=INK))
        d.add(String(bar_x + aw + 2.2 * mm, y + 0.9 * mm, f"{at:.1f}s ({ast} stops)  ·  -{pct:.1f}%", fontName="Courier-Bold", fontSize=5.8, fillColor=INK))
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
    if total_pages <= 20:
        selected = [(i + 1, p, "FULL") for i, p in enumerate(pages)]
        mode_desc = f"Complete unredacted source ({total_pages} pages)"
    else:
        selected = (
            [(i + 1, pages[i], "FIRST 10") for i in range(10)]
            + [(total_pages - 10 + i + 1, pages[total_pages - 10 + i], "LAST 10") for i in range(10)]
        )
        mode_desc = f"Pages 1-10 and {total_pages - 9}-{total_pages} of {total_pages} total unredacted pages"

    out_path = DOCS / "aven_Source_Code_Deposit.pdf"
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4

    # Minimal white-canvas cover page
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8.0)
    c.drawString(MARGIN, h - 24 * mm, "INDIA COPYRIGHT OFFICE  ·  FORM XIV SOURCE CODE DEPOSIT")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 32)
    c.drawString(MARGIN, h - 38 * mm, TITLE)
    c.setFillColor(TEXT)
    c.setFont("Helvetica", 11.5)
    c.drawString(MARGIN, h - 46 * mm, SUBTITLE)
    c.setStrokeColor(INK)
    c.setLineWidth(1.0)
    c.line(MARGIN, h - 52 * mm, w - MARGIN, h - 52 * mm)

    # Quiet stat row
    stat_y = h - 75 * mm
    stat_w = CONTENT_W / 4
    c.setFillColor(TINT_ALT)
    c.setStrokeColor(RULE_SOFT)
    c.roundRect(MARGIN, stat_y, CONTENT_W, 17 * mm, 8, stroke=1, fill=1)
    for i, (val, lbl) in enumerate([
        (str(len(file_stats)), "Core files"),
        (f"{total_lines:,}", "Source lines"),
        (str(total_pages), "Total pages"),
        (str(len(selected)), "Deposited pages"),
    ]):
        sx = MARGIN + i * stat_w
        if i > 0:
            c.setStrokeColor(RULE_SOFT)
            c.line(sx, stat_y + 2 * mm, sx, stat_y + 15 * mm)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 14.5)
        c.drawString(sx + 5 * mm, stat_y + 8.7 * mm, val)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 6.8)
        c.drawString(sx + 5 * mm, stat_y + 3.5 * mm, lbl)

    y = h - 92 * mm
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 8.8)
    c.drawString(MARGIN, y, "Details")
    y -= 4 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(0.75)
    c.line(MARGIN, y, w - MARGIN, y)
    y -= 6.5 * mm
    for k, v in [
        ("Title", FULL_TITLE),
        ("Category", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"),
        ("Deposit", mode_desc),
        ("Scope", "Core headless engine and ML trainer (no redactions)"),
        ("Exclusions", "Third-party libraries and fonts listed in NOTICE.md"),
        ("Date", TODAY),
    ]:
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Bold", 7.4)
        c.drawString(MARGIN, y, k)
        c.setFillColor(TEXT)
        c.setFont("Helvetica", 8.0)
        c.drawString(MARGIN + 30 * mm, y, v)
        y -= 6.0 * mm
        c.setStrokeColor(RULE_SOFT)
        c.setLineWidth(0.4)
        c.line(MARGIN, y + 2.5 * mm, w - MARGIN, y + 2.5 * mm)

    y -= 8 * mm
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 8.8)
    c.drawString(MARGIN, y, "Core File Index")
    y -= 4 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(0.75)
    c.line(MARGIN, y, w - MARGIN, y)
    y -= 5.8 * mm
    for rel, count in file_stats:
        c.setFillColor(TEXT)
        c.setFont("Courier", 7.8)
        c.drawString(MARGIN, y, rel)
        c.setFillColor(MUTED)
        c.setFont("Courier", 7.8)
        c.drawRightString(w - MARGIN, y, f"{count} lines")
        y -= 5.6 * mm
        c.setStrokeColor(RULE_SOFT)
        c.setLineWidth(0.35)
        c.line(MARGIN, y + 2.4 * mm, w - MARGIN, y + 2.4 * mm)

    y -= 9 * mm
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 8.8)
    c.drawString(MARGIN, y, "Authors")
    y -= 4 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(0.75)
    c.line(MARGIN, y, w - MARGIN, y)
    y -= 6.0 * mm
    c.setFont("Helvetica", 8.0)
    for row_i in range(0, len(AUTHORS_PUBLIC), 2):
        for col_i, pair in enumerate(AUTHORS_PUBLIC[row_i : row_i + 2]):
            ox = MARGIN + col_i * 88 * mm
            c.setFillColor(MUTED)
            c.drawString(ox, y, pair[0])
            c.setFillColor(TEXT)
            c.drawString(ox + 12 * mm, y, pair[1])
        y -= 5.6 * mm

    c.setFillColor(LIGHT)
    c.setFont("Helvetica", 6.9)
    c.drawString(MARGIN, 10 * mm, f"{COPYRIGHT}  ·  Unredacted source code deposit")
    c.drawRightString(w - MARGIN, 10 * mm, "Cover")
    c.showPage()

    # Unredacted code pages — quiet header & footer
    for idx_in_dep, (orig_page_num, page_lines, section_tag) in enumerate(selected, start=1):
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 7.4)
        c.drawString(MARGIN, h - 10 * mm, TITLE)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 6.9)
        c.drawRightString(w - MARGIN, h - 10 * mm, f"{section_tag}  ·  Source p. {orig_page_num} / {total_pages}  ·  {idx_in_dep} of {len(selected)}")
        c.setStrokeColor(RULE_SOFT)
        c.setLineWidth(0.5)
        c.line(MARGIN, h - 12.5 * mm, w - MARGIN, h - 12.5 * mm)

        y_line = h - 17.5 * mm
        for _, line_no, text in page_lines:
            if line_no == 0 and text.startswith("=== FILE:"):
                c.setFillColor(TINT)
                c.rect(MARGIN - 1 * mm, y_line - 1.1 * mm, CONTENT_W + 2 * mm, 4.0 * mm, stroke=0, fill=1)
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

        c.setStrokeColor(RULE_SOFT)
        c.line(MARGIN, 11.5 * mm, w - MARGIN, 11.5 * mm)
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 6.5)
        c.drawString(MARGIN, 7.8 * mm, COPYRIGHT)
        c.drawRightString(w - MARGIN, 7.8 * mm, f"Page {orig_page_num} of {total_pages}")
        c.showPage()

    c.save()
    return len(file_stats), total_lines, total_pages


# ---------------------------------------------------------------------------
# 2. Clean Form XIV & Co-Author Declaration PDF (2 airy pages)
# ---------------------------------------------------------------------------
def build_form_xiv_draft_pdf() -> None:
    out_path = DOCS / "aven_Form_XIV_Draft.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=19 * mm, bottomMargin=19 * mm,
        title="Aven Form XIV", author="Aven Authors",
    )

    story = [
        Paragraph("India Copyright Office  ·  Literary Work (Computer Software)", styles["eyebrow"]),
        Paragraph("Form XIV", styles["wordmark"]),
        Paragraph(FULL_TITLE, styles["subtitle"]),
        rule(space_before=6, space_after=8, color=INK, thickness=0.9),

        Paragraph("Statement of Particulars", styles["section"]),
        clean_table(
            ["Item", "Field", "Entry"],
            [
                ["1", "Applicant", "___________________________________________________________________"],
                ["2", "Interest", "Author / Joint Owner"],
                ["3", "Class of Work", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"],
                ["4", "Title", FULL_TITLE],
                ["5", "Language", "TypeScript, Python"],
                ["6", "Authors", "6 joint authors listed on Page 2 (Nationality: Indian)"],
                ["7", "Publication", "[  ] Unpublished    [  ] Published — 2027, India"],
                ["8", "Publisher", "___________________________________________________________________"],
                ["9", "Owner(s)", "Same as Authors (or as declared in attached NOC)"],
                ["10", "Deposit", "aven_Source_Code_Deposit.pdf (First 10 & Last 10 unredacted pages)"],
            ],
            [12 * mm, 32 * mm, 130 * mm],
            styles,
            mono_cols={0},
            bold_cols={1},
            pad_y=6.2,
        ),

        Spacer(1, 10),
        Paragraph("Statement of Further Particulars", styles["section"]),
        clean_table(
            ["Item", "Question", "Response"],
            [
                ["(a)", "Original work", "Yes"],
                ["(b)", "Translation or adaptation", "No"],
                ["(c)", "Third-party code claimed", "No (dependencies excluded per NOTICE.md)"],
            ],
            [12 * mm, 64 * mm, 98 * mm],
            styles,
            mono_cols={0},
            pad_y=6.2,
        ),

        PageBreak(),
        Paragraph("Authors & Co-Author Declaration", styles["section"]),
        clean_table(
            ["Roll", "Full Name", "Email", "Phone", "Residential Address"],
            [[r, n, e, p, ""] for r, n, e, p in AUTHORS_PRIVATE],
            [14 * mm, 44 * mm, 49 * mm, 24 * mm, 43 * mm],
            styles,
            mono_cols={0, 3},
            pad_y=7.2,
        ),

        Spacer(1, 10),
        Paragraph("Declaration & No Objection Certificate", styles["section"]),
        Paragraph(
            f"We, the undersigned joint authors, declare that the particulars stated above for <b>{escape(FULL_TITLE)}</b> "
            "are true, that the deposited source code is original and cleared for copyright registration, and that we have "
            "no objection to this application being filed on behalf of all authors.",
            styles["body"],
        ),
        Spacer(1, 8),
        Table(
            [
                [
                    Paragraph(
                        f"<b>{escape(AUTHORS_PRIVATE[i][1])}</b><br/>"
                        f"<font size='7' color='#666666'>{AUTHORS_PRIVATE[i][0]}  ·  {AUTHORS_PRIVATE[i][3]}</font><br/><br/><br/>"
                        "<font size='6.8' color='#949494'>Signature / Date</font>",
                        styles["td"],
                    )
                    for i in (row_start, row_start + 1)
                ]
                for row_start in (0, 2, 4)
            ],
            colWidths=[85 * mm, 85 * mm],
            rowHeights=[26 * mm, 26 * mm, 26 * mm],
            style=TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]),
        ),
        Spacer(1, 16),
        Paragraph("Department Approval", styles["section"]),
        Table(
            [[
                Paragraph(
                    "Faculty Coordinator / HoD, Department of AIML — ZCOER, Pune",
                    styles["td"],
                ),
                Paragraph(
                    "<font color='#949494'>Signature &amp; Date</font>",
                    ParagraphStyle("rs", fontName="Helvetica", fontSize=7.2, alignment=2, textColor=LIGHT),
                ),
            ]],
            colWidths=[116 * mm, 58 * mm],
            rowHeights=[18 * mm],
            style=TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.7, INK),
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]),
        ),
    ]

    doc.build(story, onFirstPage=make_chrome("Form XIV", 2), onLaterPages=make_chrome("Form XIV", 2))


# ---------------------------------------------------------------------------
# 3. Minimal Final College Submission Dossier (exact 3 airy pages)
# ---------------------------------------------------------------------------
def build_college_submission_dossier_pdf(ml: dict) -> None:
    out_path = DOCS / "aven_College_Submission_Dossier.pdf"
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=19 * mm, bottomMargin=19 * mm,
        title="Aven Copyright Submission", author="Aven Authors",
    )
    m = ml["metrics"]

    story = [
        # ---------------- PAGE 1: Cover, Team & Filing Record ----------------
        Paragraph("Zeal College of Engineering &amp; Research, Pune  ·  Department of AIML", styles["eyebrow"]),
        Paragraph("Patent Law for Engineers &amp; Scientists  ·  CIE-II, Activity 3 (Copyright Filing)", styles["caption"]),
        Spacer(1, 4),
        Paragraph(TITLE, styles["wordmark"]),
        Paragraph(SUBTITLE, styles["subtitle"]),
        rule(space_before=7, space_after=10, color=INK, thickness=0.9),
        stat_row(styles, [
            ("2,884", "Core lines"),
            ("97", "ML parameters"),
            ("1.223 s", "Test MAE"),
            ("85.6%", "Max speedup"),
        ]),

        Spacer(1, 8),
        Paragraph("Submitted By", styles["section"]),
        clean_table(
            ["Roll", "Name", "Email", "Phone"],
            [list(r) for r in AUTHORS_PRIVATE],
            [16 * mm, 56 * mm, 72 * mm, 30 * mm],
            styles,
            mono_cols={0, 3},
            pad_y=5.6,
        ),

        Spacer(1, 8),
        Paragraph("Filing Record", styles["section"]),
        clean_table(
            ["Field", "Value"],
            [
                ["Title of Work", FULL_TITLE],
                ["Category", "Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)"],
                ["Repository", "github.com/SyntaXPixel/aven"],
                ["Official Diary No.", ""],
                ["Filing Date", ""],
                ["Acknowledgement No.", ""],
                ["Fee Receipt / Amount", ""],
                ["Publication Status", "[  ] Unpublished        [  ] Published"],
            ],
            [44 * mm, 130 * mm],
            styles,
            bold_cols={0},
            pad_y=6.5,
        ),

        Spacer(1, 10),
        Paragraph("Enclosed Evidence", styles["section"]),
        Table(
            [[
                Paragraph("[  ]  Filing Acknowledgement", styles["td"]),
                Paragraph("[  ]  Fee Receipt", styles["td"]),
                Paragraph("[  ]  Submitted Form XIV", styles["td"]),
                Paragraph("[  ]  Source Code Deposit", styles["td"]),
            ]],
            colWidths=[48 * mm, 32 * mm, 46 * mm, 48 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), TINT_ALT),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE_SOFT),
                ("ROUNDEDCORNERS", [7, 7, 7, 7]),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]),
        ),

        # ---------------- PAGE 2: Overview & Architecture ----------------
        PageBreak(),
        Paragraph("Overview", styles["section"]),
        Paragraph(
            "<b>Aven</b> is an interface-agnostic software engine for emergency-vehicle corridor scheduling and "
            "adaptive traffic-signal control. Intersections are managed as exclusively locked resources with calm "
            "two-phase cycles (<b>NS / EW</b>), mandatory <b>AMBER</b> (3.0 s) and <b>ALL_RED</b> (1.2 s) clearance "
            "intervals, ETA-gated preemption, and a 97-parameter neural controller (<b>aven-SignalMLP-v1</b>). "
            "The bundled Next.js web interface serves as an interactive visualization and testbed.",
            styles["body"],
        ),
        Paragraph(
            "Copyright protects the original written source code in this repository, excluding third-party packages "
            "and fonts declared in <i>NOTICE.md</i>.",
            styles["caption"],
        ),

        Spacer(1, 6),
        Paragraph("Architecture", styles["section"]),
        make_architecture_drawing(),

        Spacer(1, 8),
        Paragraph("Core Modules", styles["section"]),
        clean_table(
            ["Module", "Lines", "Responsibility"],
            [
                ["src/lib/simulation/graph.ts", "529", "Midtown road graph, off-road landmarks, binary min-heap Dijkstra"],
                ["src/lib/simulation/locks.ts", "503", "Isolation levels, wait-for DFS deadlock detection, rollback aging"],
                ["src/lib/simulation/signals.ts", "374", "Calm 2-phase (NS/EW) control, clearance phases, ETA preemption"],
                ["src/lib/simulation/vehicles.ts", "740", "Vehicle physics, yielding, rerouting, baseline comparison toggle"],
                ["src/lib/simulation/benchmark.ts", "135", "Deterministic paired A/B runner at 20 Hz"],
                ["src/lib/simulation/model/signalPredictor.ts", "62", "Zero-dependency forward pass (6 → 12 tanh → 1)"],
                ["src/lib/simulation/model/signalModelData.ts", "176", "Exported scaler statistics and 97 trained weights"],
                ["ml/train_signal_model.py", "365", "Offline NumPy counterfactual rollout generator and trainer"],
            ],
            [70 * mm, 14 * mm, 90 * mm],
            styles,
            mono_cols={0, 1},
            pad_y=5.4,
        ),

        Spacer(1, 6),
        Paragraph("Algorithm Summary", styles["section"]),
        Paragraph(
            "<b>Routing:</b> Binary min-heap Dijkstra in O((V + E) log V) with excluded deadlocked nodes and live "
            "queue congestion penalties.<br/>"
            "<b>Concurrency:</b> Prioritized write transactions (Ambulance P1, Fire P2, Police P3) supporting "
            "SERIALIZABLE (2-hop), REPEATABLE_READ (1-hop), and READ_COMMITTED with rollback aging.<br/>"
            "<b>Preemption:</b> Locked intersections hold <i>armed</i> until ETA falls within queue-scaled lead time, "
            "avoiding premature red-light disruption.",
            styles["body"],
        ),

        # ---------------- PAGE 3: Results & Evaluation ----------------
        PageBreak(),
        Paragraph("Adaptive Signal Model  ·  aven-SignalMLP-v1", styles["section"]),
        clean_table(
            ["Controller", "MAE (s)", "RMSE (s)", "R²", "Delay (veh-s)"],
            [
                ["Oracle", "—", "—", "—", f"{m['oracle_delay_veh_sec']:.2f}"],
                ["Fixed 15 s", f"{m['fixed_15s']['mae_sec']:.3f}", f"{m['fixed_15s']['rmse_sec']:.3f}", f"{m['fixed_15s']['r2']:.4f}", f"{m['fixed_15s']['mean_cumulative_delay_veh_sec']:.2f}"],
                ["Rule baseline", f"{m['rule_based']['mae_sec']:.3f}", f"{m['rule_based']['rmse_sec']:.3f}", f"{m['rule_based']['r2']:.4f}", f"{m['rule_based']['mean_cumulative_delay_veh_sec']:.2f}"],
                ["aven-SignalMLP-v1", f"{m['ml_adaptive']['mae_sec']:.3f}", f"{m['ml_adaptive']['rmse_sec']:.3f}", f"{m['ml_adaptive']['r2']:.4f}", f"{m['ml_adaptive']['mean_cumulative_delay_veh_sec']:.2f}"],
            ],
            [56 * mm, 27 * mm, 27 * mm, 26 * mm, 38 * mm],
            styles,
            mono_cols={1, 2, 3, 4},
            bold_last_row=True,
            pad_y=5.6,
        ),
        Paragraph(
            f"3,600 synthetic counterfactual rollouts (540 held-out test states, seed 42). "
            f"Delay change: -{m['delay_reduction_vs_rule_pct']:.2f}% vs rule baseline, "
            f"-{m['delay_reduction_vs_fixed_pct']:.2f}% vs fixed 15 s. Synthetic fluid-queue data, not field sensors.",
            styles["caption"],
        ),

        Spacer(1, 8),
        Paragraph("Paired Corridor Benchmarks  ·  Seed 2027", styles["section"]),
        make_benchmark_chart(),
        Spacer(1, 6),
        clean_table(
            ["Route", "Baseline", "Aven", "Stops", "Reduction"],
            [
                [f"{r} ({meta})", f"{bt:.1f}s", f"{at:.1f}s", f"{bs} → {ast}", f"{pct:.1f}%"]
                for r, meta, bt, bs, at, ast, pct in BENCHMARKS
            ],
            [68 * mm, 26 * mm, 24 * mm, 28 * mm, 28 * mm],
            styles,
            mono_cols={1, 2, 3, 4},
            pad_y=5.4,
        ),

        Spacer(1, 8),
        Paragraph("Verification", styles["section"]),
        stat_row(styles, [
            ("18 / 18", "Unit tests passed"),
            ("0", "TypeScript errors"),
            ("0", "ESLint warnings"),
            ("Pass", "Production build"),
        ]),

        Spacer(1, 14),
        Paragraph("Evaluation &amp; Sign-Off", styles["section"]),
        clean_table(
            ["Criterion", "Max Marks", "Awarded"],
            [
                ["Online filing and official acknowledgement", "12", ""],
                ["Individual viva", "8", ""],
                ["Total", "20", ""],
            ],
            [110 * mm, 32 * mm, 32 * mm],
            styles,
            mono_cols={1, 2},
            bold_last_row=True,
            pad_y=6.5,
        ),
        Spacer(1, 16),
        Table(
            [[
                Paragraph("<font color='#949494' size='7'>Student Representative  ·  Signature &amp; Date</font>", styles["td"]),
                Paragraph("<font color='#949494' size='7'>Faculty Coordinator / HoD  ·  Signature &amp; Date</font>", ParagraphStyle(
                    "r2", fontName="Helvetica", fontSize=7, alignment=2, textColor=LIGHT,
                )),
            ]],
            colWidths=[87 * mm, 87 * mm],
            rowHeights=[18 * mm],
            style=TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.7, INK),
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]),
        ),
    ]

    doc.build(story, onFirstPage=make_chrome("Copyright Submission", 3), onLaterPages=make_chrome("Copyright Submission", 3))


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
