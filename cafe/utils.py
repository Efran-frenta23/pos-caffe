import io
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table as RLTable, TableStyle
from reportlab.lib import colors

CAFE_NAME = "KOPI NUSANTARA"
CAFE_TAGLINE = "Fresh Brew, Good Vibes"
CAFE_ADDRESS = "Jl. Kopi Nikmat No. 42, Jakarta"


def format_rupiah(amount):
    return f"Rp {amount:,.0f}".replace(",", ".")


def generate_thermal_text(order, width=32):
    """Generate thermal printer text format (58mm / 80mm)."""
    if width == 32:
        line = '-' * 32
    else:
        line = '-' * 48

    lines = []
    lines.append(CAFE_NAME.center(width))
    lines.append(CAFE_TAGLINE.center(width))
    lines.append(line)
    lines.append(f"Meja: {order.table.nomor_meja if order.table else '-'}")
    lines.append(f"Tanggal: {timezone.localtime(order.tanggal).strftime('%d-%m-%Y %H:%M')}")
    lines.append(f"Order: #{order.pk}")
    lines.append(line)

    for item in order.items.select_related('menu').all():
        name = item.menu.nama
        qty_price = f"{item.jumlah} x {item.menu.harga}"
        if len(name) + len(qty_price) + 2 > width:
            lines.append(name[:width])
            lines.append(qty_price.rjust(width))
        else:
            spaces = width - len(name) - len(qty_price)
            lines.append(f"{name}{' ' * spaces}{qty_price}")
        sub = format_rupiah(item.subtotal)
        lines.append(sub.rjust(width))

    lines.append(line)
    total_text = f"TOTAL: {format_rupiah(order.total_harga)}"
    lines.append(total_text.rjust(width))
    lines.append(line)
    lines.append("Terima Kasih!".center(width))
    lines.append("")

    return '\n'.join(lines)


def generate_pdf_receipt(order):
    """Generate PDF receipt using reportlab Platypus."""
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=(80 * mm, 250 * mm),
        topMargin=5 * mm,
        bottomMargin=5 * mm,
        leftMargin=5 * mm,
        rightMargin=5 * mm,
    )

    styles = getSampleStyleSheet()
    style_center = ParagraphStyle('Center', parent=styles['Normal'], alignment=TA_CENTER, fontSize=8)
    style_title = ParagraphStyle('Title2', parent=styles['Normal'], alignment=TA_CENTER, fontSize=12, spaceAfter=2, fontName='Helvetica-Bold')
    style_subtitle = ParagraphStyle('Subtitle', parent=styles['Normal'], alignment=TA_CENTER, fontSize=7, textColor=colors.gray)
    style_normal = ParagraphStyle('Normal2', parent=styles['Normal'], fontSize=8)
    style_right = ParagraphStyle('Right', parent=styles['Normal'], alignment=TA_RIGHT, fontSize=8)
    style_total = ParagraphStyle('Total', parent=styles['Normal'], alignment=TA_RIGHT, fontSize=10, fontName='Helvetica-Bold')

    elements = []

    # Header
    elements.append(Paragraph(CAFE_NAME, style_title))
    elements.append(Paragraph(CAFE_TAGLINE, style_subtitle))
    elements.append(Paragraph(CAFE_ADDRESS, style_subtitle))
    elements.append(Spacer(1, 3 * mm))

    # Separator
    elements.append(Paragraph("=" * 40, style_center))
    elements.append(Spacer(1, 2 * mm))

    # Order info
    tanggal = timezone.localtime(order.tanggal).strftime('%d-%m-%Y %H:%M')
    elements.append(Paragraph(f"<b>Order:</b> #{order.pk}", style_normal))
    elements.append(Paragraph(f"<b>Meja:</b> {order.table.nomor_meja if order.table else '-'}", style_normal))
    elements.append(Paragraph(f"<b>Tanggal:</b> {tanggal}", style_normal))
    elements.append(Spacer(1, 2 * mm))
    elements.append(Paragraph("-" * 40, style_center))
    elements.append(Spacer(1, 2 * mm))

    # Items table
    table_data = [['Item', 'Qty', 'Subtotal']]
    for item in order.items.select_related('menu').all():
        table_data.append([
            item.menu.nama,
            str(item.jumlah),
            format_rupiah(item.subtotal),
        ])

    col_widths = [35 * mm, 10 * mm, 22 * mm]
    t = RLTable(table_data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.black),
    ]))
    elements.append(t)

    elements.append(Spacer(1, 2 * mm))
    elements.append(Paragraph("-" * 40, style_center))
    elements.append(Spacer(1, 2 * mm))

    # Total
    elements.append(Paragraph(f"<b>TOTAL: {format_rupiah(order.total_harga)}</b>", style_total))
    elements.append(Spacer(1, 3 * mm))
    elements.append(Paragraph("=" * 40, style_center))
    elements.append(Spacer(1, 3 * mm))

    # Footer
    elements.append(Paragraph("Terima Kasih Atas Kunjungan Anda!", style_center))
    elements.append(Paragraph(CAFE_NAME, style_center))

    doc.build(elements)
    buffer.seek(0)
    return buffer
