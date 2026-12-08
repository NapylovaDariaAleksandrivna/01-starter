"""Build a PDF from a saved proposal snapshot, never from the live catalog."""

from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .money import format_rub


def build_pdf(proposal: dict) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Proposal {proposal['id']}",
        author="Proposal Builder",
    )

    styles = getSampleStyleSheet()
    story = [
        Paragraph("Commercial Proposal", styles["Title"]),
        Spacer(1, 4 * mm),
        Paragraph(f"Proposal #: {proposal['id']}", styles["BodyText"]),
        Paragraph(f"Client: {escape(proposal['client_name'])}", styles["BodyText"]),
        Spacer(1, 8 * mm),
    ]

    table_data = [["Service", "Qty", "Unit Price", "Line Total"]]
    for item in proposal["items"]:
        table_data.append(
            [
                item["name"],
                str(item["quantity"]),
                format_rub(item["unit_price_minor"]),
                format_rub(item["line_total_minor"]),
            ]
        )

    items_table = Table(
        table_data,
        colWidths=[70 * mm, 14 * mm, 42 * mm, 42 * mm],
        repeatRows=1,
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1f2d3d")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b8c4d2")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.extend([items_table, Spacer(1, 8 * mm)])

    summary_data = [
        ["Subtotal", format_rub(proposal["subtotal_minor"])],
        [f"Discount ({proposal['discount_rate']}%)", format_rub(proposal["discount_minor"])],
        ["Total", format_rub(proposal["total_minor"])],
    ]
    summary_table = Table(summary_data, colWidths=[80 * mm, 48 * mm], hAlign="RIGHT")
    summary_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (-1, -1), 0.75, colors.HexColor("#1f2d3d")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(summary_table)

    document.build(story)
    return buffer.getvalue()
