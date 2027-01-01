"""Generate realistic synthetic demonstration documents for DocuFlow AI."""

from io import BytesIO
from pathlib import Path
import random

import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parents[1] / "test_documents"
OUT.mkdir(parents=True, exist_ok=True)


def _font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_invoice_pdf(path: Path, inv_no: str, supplier: str, customer: str, inv_date: str, due_date: str, currency: str, items: list[tuple[str, int, float]], tax_rate: float = 0.20):
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    # Header bar
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, h - 40 * mm, w, 40 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#2dd4bf"))
    c.setFont("Helvetica-Bold", 24)
    c.drawString(20 * mm, h - 22 * mm, "INVOICE")
    c.setFillColor(colors.white)
    c.setFont("Helvetica", 11)
    c.drawRightString(w - 20 * mm, h - 18 * mm, supplier)
    c.drawRightString(w - 20 * mm, h - 24 * mm, "14 Innovation Blvd, Casablanca")
    c.drawRightString(w - 20 * mm, h - 30 * mm, "billing@atlascloud.example  |  +212 522 001 940")

    y = h - 55 * mm
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(20 * mm, y, f"Invoice Number: {inv_no}")
    y -= 6 * mm
    c.drawString(20 * mm, y, f"Supplier: {supplier}")
    y -= 6 * mm
    c.drawString(20 * mm, y, f"Customer: {customer}")
    y -= 6 * mm
    c.drawString(20 * mm, y, f"Date: {inv_date}")
    y -= 6 * mm
    c.drawString(20 * mm, y, f"Due Date: {due_date}")

    # Table header
    y -= 16 * mm
    c.setFillColor(colors.HexColor("#e2e8f0"))
    c.rect(20 * mm, y - 2 * mm, w - 40 * mm, 9 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(23 * mm, y + 1 * mm, "Description")
    c.drawString(115 * mm, y + 1 * mm, "Qty")
    c.drawString(135 * mm, y + 1 * mm, "Unit Price")
    c.drawRightString(w - 23 * mm, y + 1 * mm, "Amount")

    subtotal = 0.0
    c.setFont("Helvetica", 10)
    for desc, qty, price in items:
        y -= 10 * mm
        amt = qty * price
        subtotal += amt
        c.drawString(23 * mm, y, desc)
        c.drawString(115 * mm, y, str(qty))
        c.drawString(135 * mm, y, f"{price:.2f}")
        c.drawRightString(w - 23 * mm, y, f"{amt:.2f}")
        c.setStrokeColor(colors.HexColor("#cbd5e1"))
        c.line(20 * mm, y - 3 * mm, w - 20 * mm, y - 3 * mm)

    tax = round(subtotal * tax_rate, 2)
    total = round(subtotal + tax, 2)

    y -= 16 * mm
    c.setFont("Helvetica", 11)
    c.drawString(120 * mm, y, f"Subtotal: {subtotal:.2f} {currency}")
    y -= 7 * mm
    c.drawString(120 * mm, y, f"Tax: {tax:.2f} {currency}")
    y -= 10 * mm
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(115 * mm, y - 3 * mm, w - 135 * mm, 10 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#2dd4bf"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(120 * mm, y, f"Total: {total:.2f} {currency}")

    c.setFillColor(colors.HexColor("#64748b"))
    c.setFont("Helvetica", 9)
    c.drawString(20 * mm, 24 * mm, "Payment Terms: Net 30 days. Synthetic demonstration document generated for DocuFlow AI.")
    c.save()


def make_scanned_invoice(source_pdf: Path, out_pdf: Path):
    with pymupdf.open(source_pdf) as pdf:
        pix = pdf[0].get_pixmap(matrix=pymupdf.Matrix(2.2, 2.2), alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    # Subtle realistic scan angle and slight softness
    img = img.rotate(1.1, expand=True, fillcolor=(248, 247, 244))
    img = img.filter(ImageFilter.GaussianBlur(radius=0.35))
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=82)
    with pymupdf.open() as scan:
        page = scan.new_page(width=595, height=842)
        page.insert_image(page.rect, stream=buf.getvalue())
        scan.save(str(out_pdf))


def make_receipt_png(path: Path):
    img = Image.new("RGB", (900, 1280), (255, 255, 255))
    d = ImageDraw.Draw(img)
    title_f, body_f, bold_f = _font(40, True), _font(28), _font(30, True)
    d.rectangle([0, 0, 900, 130], fill=(15, 23, 42))
    d.text((60, 42), "RECEIPT  /  TICKET DE CAISSE", fill=(45, 212, 191), font=title_f)
    lines = [
        ("Merchant: Cafe Atlas Express", bold_f),
        ("Address: 22 Avenue Mohammed V, Marrakech", body_f),
        ("Date: 2026-12-18", body_f),
        ("Time: 14:25:00", body_f),
        ("Payment Method: CARD", body_f),
        ("----------------------------------------", body_f),
        ("2x Espresso Roast          36.00 MAD", body_f),
        ("1x Almond Croissant        22.00 MAD", body_f),
        ("1x Fresh Orange Juice      24.00 MAD", body_f),
        ("----------------------------------------", body_f),
        ("Subtotal: 74.55 MAD", body_f),
        ("Tax: 7.45 MAD", body_f),
        ("Total: 82.00 MAD", bold_f),
        ("", body_f),
        ("Cashier: #04   Thank you for your visit!", body_f),
    ]
    y = 180
    for text, f in lines:
        d.text((65, y), text, fill=(15, 23, 42), font=f)
        y += 62
    img.save(path, format="PNG")


def make_contract_pdf(path: Path):
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, h - 32 * mm, w, 32 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(20 * mm, h - 20 * mm, "SERVICE LEVEL AGREEMENT CONTRACT")
    y = h - 50 * mm
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 11)
    fields = [
        "Parties: Atlas Cloud SARL; Horizon Logistics Group",
        "Start Date: 2026-01-01",
        "End Date: 2027-12-31",
        "Renewal: Automatic annual renewal with 60 days notice",
        "Obligations: 99.9% platform uptime; Monthly security reports; Local data privacy",
    ]
    for line in fields:
        c.drawString(20 * mm, y, line)
        y -= 10 * mm
    y -= 6 * mm
    c.setFont("Helvetica", 10.5)
    clauses = [
        "Article 1 - Scope of Services: The provider agrees to deliver secure document",
        "processing, OCR extraction, and structured archival services under strict local",
        "confidentiality standards.",
        "",
        "Article 2 - Confidentiality & Data Protection: All uploaded records remain within",
        "the client's private infrastructure. No external third-party training is permitted.",
        "",
        "Article 3 - Termination: Either party may terminate this contract prior to the",
        "renewal date with sixty (60) days written notice.",
    ]
    for line in clauses:
        c.drawString(20 * mm, y, line)
        y -= 6.5 * mm
    c.save()


def make_admin_pdf(path: Path):
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, h - 30 * mm, w, 30 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#2dd4bf"))
    c.setFont("Helvetica-Bold", 19)
    c.drawString(20 * mm, h - 19 * mm, "ATTESTATION ADMINISTRATIVE")
    y = h - 52 * mm
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 11.5)
    for line in [
        "Document: Administrative Notice / Attestation officielle",
        "Requester: Nadia El Amrani",
        "Reference: ADM-2026-8841",
        "Date: 2026-12-10",
        "Service: Human Resources Department",
    ]:
        c.drawString(20 * mm, y, line)
        y -= 10 * mm
    y -= 8 * mm
    c.setFont("Helvetica", 11)
    c.drawString(20 * mm, y, "This official certificate confirms that the requester is registered in good standing")
    c.drawString(20 * mm, y - 7 * mm, "for the current academic and administrative year 2026-2027.")
    c.save()


def make_form_jpg(path: Path):
    img = Image.new("RGB", (1240, 1754), (255, 255, 255))
    d = ImageDraw.Draw(img)
    title_f, h2_f, body_f = _font(44, True), _font(32, True), _font(28)
    d.rectangle([0, 0, 1240, 170], fill=(15, 23, 42))
    d.text((70, 58), "APPLICATION FORM — ACCESS REQUEST", fill=(255, 255, 255), font=title_f)
    y = 240
    fields = [
        ("Requester:", "Youssef Benali"),
        ("Reference:", "FRM-2026-309"),
        ("Date:", "2026-12-15"),
        ("Service:", "IT Infrastructure & AI Lab"),
        ("Request Type:", "Private GPU & Document Workspace Access"),
    ]
    for label, val in fields:
        d.text((80, y), label, fill=(15, 23, 42), font=h2_f)
        d.rectangle([380, y - 8, 1140, y + 48], outline=(148, 163, 184), width=3)
        d.text((405, y), val, fill=(15, 23, 42), font=body_f)
        y += 110
    d.text((80, y + 40), "Signature: ________________________    Approved: [X] Yes   [ ] No", fill=(71, 85, 105), font=body_f)
    img.save(path, format="JPEG", quality=90)


def make_multilingual_pdf(path: Path):
    html = """
    <div dir="rtl" style="font-family: sans-serif; font-size: 13pt; color: #0f172a;">
      <h1 style="color: #0d9488;">فاتورة / INVOICE</h1>
      <p><b>المورد:</b> شركة أطلس للحلول الرقمية</p>
      <p><b>العميل:</b> Horizon Systems</p>
      <p><b>رقم الفاتورة:</b> INV-AR-2026-77</p>
      <p><b>التاريخ:</b> 2026-12-20</p>
      <p><b>المجموع الفرعي:</b> 1000.00 MAD</p>
      <p><b>الضريبة:</b> 200.00 MAD</p>
      <p><b>الإجمالي:</b> 1200.00 MAD</p>
      <p style="color:#64748b; font-size:10pt;">Document synthétique multilingue (Arabe / Français / Anglais) - DocuFlow AI</p>
    </div>
    """
    with pymupdf.open() as pdf:
        page = pdf.new_page(width=595, height=842)
        page.insert_htmlbox(pymupdf.Rect(50, 60, 545, 760), html)
        pdf.save(str(path))


def make_cv_pdf(path: Path):
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, h - 38 * mm, w, 38 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(20 * mm, h - 18 * mm, "CURRICULUM VITAE")
    c.setFillColor(colors.HexColor("#2dd4bf"))
    c.setFont("Helvetica-Bold", 14)
    c.drawString(20 * mm, h - 28 * mm, "Karim Tazi — AI & NLP Engineer")
    y = h - 55 * mm
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 11)
    for line in [
        "Name: Karim Tazi",
        "Email: karim.tazi@example.org",
        "Phone: +212 661 445 890",
        "Education: Engineering Degree in Computer Science & AI, EMSI Marrakech",
        "Skills: Python; PyTorch; FastAPI; NLP; Transformers; OCR; React; Docker",
        "Experience: ML Intern at Atlas Labs; Final-year project DocuFlow AI",
    ]:
        c.drawString(20 * mm, y, line)
        y -= 11 * mm
    c.save()


def main():
    inv1 = OUT / "invoice_atlas_cloud.pdf"
    make_invoice_pdf(
        inv1,
        "INV-2026-408",
        "Atlas Cloud Solutions",
        "EMSI Innovation Hub",
        "2026-12-01",
        "2026-12-31",
        "USD",
        [
            ("GPU Compute Cluster (Monthly)", 2, 180.00),
            ("Document OCR API License", 1, 140.00),
            ("Encrypted Object Storage", 1, 60.00),
        ],
    )
    inv_scan_src = OUT / "_temp_nordic.pdf"
    make_invoice_pdf(
        inv_scan_src,
        "INV-SCAN-912",
        "Nordic Tech Supplies",
        "Atlas Operations",
        "2026-11-22",
        "2026-12-22",
        "EUR",
        [
            ("High-Speed Document Scanner", 1, 450.00),
            ("Maintenance Package", 1, 90.00),
        ],
    )
    make_scanned_invoice(inv_scan_src, OUT / "invoice_scanned_nordic.pdf")
    inv_scan_src.unlink(missing_ok=True)

    make_receipt_png(OUT / "receipt_cafe_maroc.png")
    make_contract_pdf(OUT / "contract_saas_agreement.pdf")
    make_admin_pdf(OUT / "administrative_certificate.pdf")
    make_form_jpg(OUT / "form_access_request.jpg")
    make_multilingual_pdf(OUT / "invoice_multilingual_ar_en.pdf")
    make_cv_pdf(OUT / "cv_sample_engineer.pdf")

    # Invalid / unsupported files for error handling demonstration
    (OUT / "invalid_empty.pdf").write_bytes(b"")
    (OUT / "invalid_corrupt.png").write_bytes(b"not-a-valid-png-image-file-12345")
    (OUT / "unsupported_notes.txt").write_text("Plain text file is not accepted by DocuFlow AI.", encoding="utf-8")

    files = sorted(p.name for p in OUT.iterdir() if p.is_file())
    print(f"Generated {len(files)} demonstration files in {OUT}:")
    for name in files:
        print(" -", name)


if __name__ == "__main__":
    main()
