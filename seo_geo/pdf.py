"""Render a markdown proposal to PDF using reportlab."""
from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PRIMARY = HexColor("#0F172A")
ACCENT = HexColor("#0EA5E9")
MUTED = HexColor("#475569")
WHITE = HexColor("#FFFFFF")


def render_pdf(markdown_text: str, output_path: str) -> str:
    """Convert proposal markdown to a polished client-ready PDF.

    Returns the absolute path of the saved file.
    """
    out = Path(output_path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out),
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title="SEO + GEO Proposal",
    )

    styles = _styles()
    story = _build_story(markdown_text, styles)
    doc.build(story)
    return str(out)


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontSize=22,
            leading=28,
            textColor=PRIMARY,
            spaceAfter=12,
            spaceBefore=8,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontSize=16,
            leading=20,
            textColor=PRIMARY,
            spaceAfter=8,
            spaceBefore=14,
        ),
        "h3": ParagraphStyle(
            "H3",
            parent=base["Heading3"],
            fontSize=13,
            leading=17,
            textColor=ACCENT,
            spaceAfter=6,
            spaceBefore=10,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontSize=10.5,
            leading=15,
            textColor=PRIMARY,
            spaceAfter=6,
            alignment=TA_LEFT,
        ),
        "muted": ParagraphStyle(
            "Muted",
            parent=base["BodyText"],
            fontSize=9,
            leading=12,
            textColor=MUTED,
            spaceAfter=4,
        ),
        "list": ParagraphStyle(
            "List",
            parent=base["BodyText"],
            fontSize=10.5,
            leading=15,
            textColor=PRIMARY,
            leftIndent=12,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["BodyText"],
            fontSize=10.5,
            leading=14,
            textColor=WHITE,
            fontName="Helvetica-Bold",
        ),
    }


def _inline(md: str) -> str:
    md = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", md)
    md = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", md)
    md = re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', md)
    md = re.sub(r"\[(.+?)\]\((.+?)\)", r'<link href="\2" color="#0EA5E9">\1</link>', md)
    return md


def _build_story(md: str, styles: dict) -> list:
    story: list = []
    lines = md.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("# "):
            story.append(Paragraph(_inline(stripped[2:]), styles["h1"]))
        elif stripped.startswith("## "):
            story.append(Paragraph(_inline(stripped[3:]), styles["h2"]))
        elif stripped.startswith("### "):
            story.append(Paragraph(_inline(stripped[4:]), styles["h3"]))
        elif stripped == "---":
            story.append(Spacer(1, 6))
            hr = Table([[""]], colWidths=[7 * inch], rowHeights=[0.5])
            hr.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, -1), 0.5, MUTED)]))
            story.append(hr)
            story.append(Spacer(1, 6))
        elif (
            stripped.startswith("|")
            and i + 1 < len(lines)
            and re.match(r"^\|[\s\-:|]+\|$", lines[i + 1].strip())
        ):
            table_lines = [stripped]
            j = i + 2  # skip alignment row
            while j < len(lines) and lines[j].strip().startswith("|"):
                table_lines.append(lines[j].strip())
                j += 1
            story.append(_render_table(table_lines, styles))
            i = j - 1
        elif stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(
                    Paragraph(_inline(lines[i].strip()[2:]), styles["list"])
                )
                i += 1
            i -= 1
            story.append(
                ListFlowable(
                    [ListItem(it, leftIndent=12, bulletColor=ACCENT) for it in items],
                    bulletType="bullet",
                    start="•",
                )
            )
        elif re.match(r"^\d+\.\s", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s", lines[i].strip()):
                content = re.sub(r"^\d+\.\s", "", lines[i].strip())
                items.append(Paragraph(_inline(content), styles["list"]))
                i += 1
            i -= 1
            story.append(
                ListFlowable(
                    [ListItem(it, leftIndent=12) for it in items],
                    bulletType="1",
                )
            )
        elif not stripped:
            story.append(Spacer(1, 4))
        elif (
            stripped.startswith("*")
            and stripped.endswith("*")
            and not stripped.startswith("**")
        ):
            story.append(Paragraph(_inline(stripped), styles["muted"]))
        else:
            story.append(Paragraph(_inline(stripped), styles["body"]))

        i += 1

    return story


def _render_table(lines: list[str], styles: dict) -> Table:
    rows = []
    for idx, line in enumerate(lines):
        cells = [c.strip() for c in line.strip("|").split("|")]
        style = styles["table_header"] if idx == 0 else styles["body"]
        rows.append([Paragraph(_inline(c), style) for c in cells])

    col_count = max(len(r) for r in rows) if rows else 1
    col_width = 7.0 / col_count * inch

    t = Table(rows, colWidths=[col_width] * col_count, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.5, MUTED),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, MUTED),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return t
