"""
PDF receipt / invoice generator.
Saves receipts to a dedicated 'receipts/' folder inside the project.
"""

import os
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from datetime import datetime
from views import translations
from views.arparser import arparser
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics


# Create receipts directory next to this file's parent
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FONT_PATH = os.path.join(_PROJECT_ROOT, "fonts", "Amiri-Regular.ttf")
if os.path.exists(FONT_PATH):
    try:
        pdfmetrics.registerFont(TTFont("Arabic", FONT_PATH))
    except Exception:
        FONT_PATH = None
else:
    FONT_PATH = None

RECEIPTS_DIR = os.path.join(_PROJECT_ROOT, "receipts")
os.makedirs(RECEIPTS_DIR, exist_ok=True)


def generate_pdf_receipt(
    cart,
    total,
    customer_name=None,
    customer_phone=None,
    paid_amount=0.0,
    remise_amount=0.0,
    due_amount=0.0,
    is_quote=False,
    payment_type="cash",
):
    """Generate a styled PDF receipt or quotation and return the full file path."""

    current_language = getattr(translations, "CURRENT_LANGUAGE", "en")

    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"invoice_{timestamp}.pdf"
    filepath = os.path.join(RECEIPTS_DIR, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = styles["Title"]
    normal_style = styles["Normal"]
    normal_style.leading = 14

    if current_language == "ar" and FONT_PATH:
        title_style.fontName = "Arabic"
        normal_style.fontName = "Arabic"

    title_style.fontName = "Arabic" if current_language == "ar" and FONT_PATH else title_style.fontName
    title_style.leading = 20
    title_style.alignment = 1
    title_style.wordWrap = 'CJK'

    def _paragraph(text, style=None):
        if text is None:
            text = ""
        text = str(text)
        if current_language == "ar":
            text = arparser(text)
        return Paragraph(text, style or normal_style)

    title = translations.tr("GLASS STORE QUOTATION") if is_quote else translations.tr("GLASS STORE INVOICE")
    if current_language == "ar":
        title = arparser(title)

    title_style.textColor = colors.HexColor("#1f2937")
    elements.append(Paragraph(title, title_style))
    elements.append(Spacer(1, 3 * mm))
    date_text = f"{translations.tr('Date')}: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    elements.append(_paragraph(date_text))

    if customer_name or customer_phone:
        customer_text = []
        if customer_name:
            customer_text.append(f"{translations.tr('Customer')}: {customer_name}")
        if customer_phone:
            customer_text.append(f"{translations.tr('Phone')}: {customer_phone}")
        for line in customer_text:
            elements.append(_paragraph(line))

    if is_quote:
        note_text = translations.tr("Quotation only — stock not deducted")
        elements.append(_paragraph(note_text))

    elements.append(Spacer(1, 10 * mm))

    headers = [
        translations.tr("Product"),
        translations.tr("Area"),
        translations.tr("Unit"),
        translations.tr("Price (dzd/m²)"),
        translations.tr("Total"),
    ]

    if current_language == "ar":
        headers = [arparser(h) for h in headers]

    table_font = "Arabic" if current_language == "ar" and FONT_PATH else "Helvetica"
    header_style = styles["BodyText"]
    header_style.fontName = "Helvetica-Bold"
    body_style = styles["BodyText"]
    body_style.fontName = table_font
    body_style.leading = 12

    data = [[Paragraph(text, header_style) for text in headers]]

    for item in cart:
        width = item.get("width", "")
        length = item.get("length", "")
        unit_value = item.get("unit", 0.0)
        unit_price = item.get("unit_price", item.get("price", 0))
        item_total = item.get("line_total", item.get("total", unit_price * unit_value))
        product_name = item.get("display_name") or item.get("name") or translations.tr("Product")
        if current_language == "ar":
            product_name = arparser(product_name)
        area_display = f"{length} * {width}"
        data.append([
            Paragraph(str(product_name), body_style),
            Paragraph(area_display, body_style),
            Paragraph(f"{float(unit_value):.2f}", body_style),
            Paragraph(f"{float(unit_price):.2f}", body_style),
            Paragraph(f"{float(item_total):.2f}", body_style),
        ])

    grand_total = translations.tr("GRAND TOTAL")
    if current_language == "ar":
        grand_total = arparser(grand_total)

    data.append([
        Paragraph(str(grand_total), body_style),
        Paragraph("", body_style),
        Paragraph("", body_style),
        Paragraph("", body_style),
        Paragraph(f"{total:.2f}", body_style),
    ])
    table = Table(data, colWidths=[160, 120, 45, 65, 70])
    table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
        ("FONTSIZE", (0, 1), (-1, -2), 10),
        ("BOTTOMPADDING", (0, 1), (-1, -2), 6),
        ("TOPPADDING", (0, 1), (-1, -2), 6),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("TOPPADDING", (0, -1), (-1, -1), 10),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 6 * mm))

    detail_headers = [translations.tr("Description"), translations.tr("Amount")]
    if current_language == "ar":
        detail_headers = [arparser(text) for text in detail_headers]

    detail_data = [
        [Paragraph(text, header_style) for text in detail_headers],
        [
            Paragraph(arparser(translations.tr("Remise")) if current_language == "ar" else translations.tr("Remise"), body_style),
            Paragraph(arparser(f"{remise_amount:.2f}") if current_language == "ar" else f"{remise_amount:.2f}", body_style),
        ],
        [
            Paragraph(arparser(translations.tr("Paid")) if current_language == "ar" else translations.tr("Paid"), body_style),
            Paragraph(arparser(f"{paid_amount:.2f}") if current_language == "ar" else f"{paid_amount:.2f}", body_style),
        ],
        [
            Paragraph(arparser(translations.tr("Due")) if current_language == "ar" else translations.tr("Due"), body_style),
            Paragraph(arparser(f"{due_amount:.2f}") if current_language == "ar" else f"{due_amount:.2f}", body_style),
        ],
    ]

    detail_table = Table(detail_data, colWidths=[200, 120])
    detail_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (0, -1), "RIGHT" if current_language == "ar" else "LEFT"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEABOVE", (0, 1), (-1, 1), 0.5, colors.HexColor("#cccccc")),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(detail_table)
    elements.append(Spacer(1, 12 * mm))

    thanks = translations.tr("Thank you for choosing our glass studio :)")
    if current_language == "ar":
        thanks = arparser(thanks)

    elements.append(Paragraph(thanks, normal_style))


    doc.build(elements)
    return filepath

   