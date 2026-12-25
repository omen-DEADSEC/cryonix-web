"""Write a report as CSV or PDF (DR-03)."""

import csv
import io
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.core.spreadsheets import safe_cell

SAMPLE_NOTICE = (
    "Sample data: these are invented lakes, nodes, alerts and plans for testing. "
    "Do not use these numbers for decisions."
)
BRAND = colors.HexColor("#0B5C8A")


def table_values(report, rows):
    return [[str(row.get(key, "")) for _, key in report.columns] for row in rows]


def as_csv(report, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([heading for heading, _ in report.columns])
    writer.writerows([[safe_cell(cell) for cell in row] for row in table_values(report, rows)])
    # The BOM lets Excel open the file as UTF-8 (names may contain non-English letters)
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def as_pdf(report, rows, subtitle, is_sample):
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"Cryonix - {report.title}",
        author="Cryonix",
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"Cryonix · {escape(report.title)}", styles["Title"]),
        Paragraph(escape(subtitle), styles["Normal"]),
        Spacer(1, 4 * mm),
    ]
    if is_sample:
        story += [Paragraph(f"<b>{escape(SAMPLE_NOTICE)}</b>", styles["Normal"]), Spacer(1, 4 * mm)]

    if rows:
        table = Table(
            [[heading for heading, _ in report.columns], *table_values(report, rows)],
            repeatRows=1,
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F1F5F9")],
                    ),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(table)
    else:
        story.append(
            Paragraph("Nothing to report for this valley and date range.", styles["Normal"])
        )

    generated = timezone.localtime().strftime("%Y-%m-%d %H:%M")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(15 * mm, 8 * mm, f"Generated {generated} by Cryonix")
        canvas.drawRightString(landscape(A4)[0] - 15 * mm, 8 * mm, f"Page {doc.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
