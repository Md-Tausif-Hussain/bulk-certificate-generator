from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth


def _fit_font(text: str, font: str, max_size: int, max_width: float) -> int:
    size = max_size
    while size > 16 and stringWidth(text, font, size) > max_width:
        size -= 1
    return size


def create_pdf(recipient_name: str, event_name: str, issuer: str, issue_date, output_path: str | Path) -> str:
    """Create a single PDF certificate from the application's fixed template."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    page_width, page_height = landscape(A4)
    pdf = canvas.Canvas(str(output), pagesize=(page_width, page_height))

    # Decorative fixed template: double border, title, recipient, event and issuer.
    pdf.setFillColor(colors.HexColor("#FBF8F0"))
    pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)
    pdf.setStrokeColor(colors.HexColor("#B08D57"))
    pdf.setLineWidth(4)
    pdf.rect(24, 24, page_width - 48, page_height - 48, fill=0, stroke=1)
    pdf.setLineWidth(1)
    pdf.rect(34, 34, page_width - 68, page_height - 68, fill=0, stroke=1)

    pdf.setFillColor(colors.HexColor("#26364A"))
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawCentredString(page_width / 2, page_height - 105, "CERTIFICATE OF ACHIEVEMENT")
    pdf.setFillColor(colors.HexColor("#555555"))
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(page_width / 2, page_height - 145, "This certificate is proudly presented to")

    name_font = _fit_font(recipient_name, "Helvetica-Bold", 32, page_width - 130)
    pdf.setFillColor(colors.HexColor("#9A713C"))
    pdf.setFont("Helvetica-Bold", name_font)
    pdf.drawCentredString(page_width / 2, page_height - 205, recipient_name)

    pdf.setStrokeColor(colors.HexColor("#B08D57"))
    pdf.line(page_width * .25, page_height - 220, page_width * .75, page_height - 220)
    pdf.setFillColor(colors.HexColor("#555555"))
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(page_width / 2, page_height - 260, "for successfully completing")
    event_font = _fit_font(event_name, "Helvetica-Bold", 22, page_width - 130)
    pdf.setFillColor(colors.HexColor("#26364A"))
    pdf.setFont("Helvetica-Bold", event_font)
    pdf.drawCentredString(page_width / 2, page_height - 295, event_name)

    pdf.setFillColor(colors.HexColor("#555555"))
    pdf.setFont("Helvetica", 11)
    pdf.drawCentredString(page_width / 2, 105, f"Issued on {issue_date}")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawCentredString(page_width / 2, 80, issuer)
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawCentredString(page_width / 2, 60, "Authorized issuer")
    pdf.save()
    return str(output)
