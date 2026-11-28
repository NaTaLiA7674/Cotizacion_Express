import base64
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from app.domain.ports import PdfPort

BOGOTA = timezone(timedelta(hours=-5))


def _text(value: object, fallback: str = "") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text or fallback


def _amount_text(value: object, include_currency: bool = False) -> str:
    currency = "COP"
    amount = value
    if isinstance(value, dict):
        amount = value.get("amount", "0")
        currency = _text(value.get("currency"), "COP")
    try:
        formatted = f"{Decimal(_text(amount, '0')):,.2f}"
        formatted = formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    except (InvalidOperation, TypeError, ValueError):
        formatted = _text(amount, "0,00")
    if include_currency:
        return f"$ {formatted} {currency}" if currency == "COP" else f"{formatted} {currency}"
    return formatted


def _date_text(value: object) -> str:
    raw = _text(value)
    if not raw:
        return ""
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        parsed = parsed.replace(tzinfo=BOGOTA) if parsed.tzinfo is None else parsed.astimezone(BOGOTA)
        return parsed.strftime("%d/%m/%Y")
    except ValueError:
        return raw


class ReportLabRenderer(PdfPort):
    def render(self, snapshot: dict, settings: dict) -> bytes:
        preview = bool(settings.get("preview", False))
        buffer = BytesIO()
        page = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        y = height - 20 * mm

        logo = settings.get("logo_blob")
        if logo:
            try:
                image_buffer = BytesIO(base64.b64decode(logo) if isinstance(logo, str) else logo)
                from reportlab.lib.utils import ImageReader

                page.drawImage(ImageReader(image_buffer), 20 * mm, y - 18 * mm, width=30 * mm, height=18 * mm)
            except Exception:
                pass

        page.setFont("Helvetica-Bold", 16)
        page.drawString(20 * mm, y, _text(settings.get("razon_social"), "Cotización Express"))
        y -= 7 * mm
        page.setFont("Helvetica", 9)
        nit = _text(settings.get("nit"))
        nit_line = f"NIT {nit}" if nit else ""
        direccion = _text(settings.get("direccion"))
        if direccion:
            nit_line = f"{nit_line}  |  {direccion}" if nit_line else direccion
        if nit_line:
            page.drawString(20 * mm, y, nit_line)
        y -= 5 * mm
        contacto = "  |  ".join(
            parte
            for parte in (_text(settings.get("telefono_contacto")), _text(settings.get("email_contacto")))
            if parte
        )
        if contacto:
            page.drawString(20 * mm, y, contacto)
        y -= 12 * mm

        title = f"Cotización {snapshot.get('quote_number', 'PREVIEW')} v{snapshot.get('version', 1)}"
        if preview:
            title = "VISTA PREVIA NO OFICIAL"
        page.setFont("Helvetica-Bold", 13)
        page.drawString(20 * mm, y, title)
        y -= 8 * mm
        page.setFont("Helvetica", 9)
        cliente = _text((snapshot.get("customer") or {}).get("nombre"), "-")
        page.drawString(20 * mm, y, f"Cliente: {cliente}")
        y -= 5 * mm
        fecha = _date_text(snapshot.get("issue_date"))
        vigencia = _date_text(snapshot.get("valid_until"))
        page.drawString(20 * mm, y, f"Fecha: {fecha}  Vigencia: {vigencia}")
        y -= 12 * mm

        page.setFont("Helvetica-Bold", 9)
        page.drawString(20 * mm, y, "Descripción")
        page.drawString(105 * mm, y, "Cant.")
        page.drawString(125 * mm, y, "Vr. unitario")
        page.drawString(160 * mm, y, "Total")
        y -= 6 * mm
        page.setFont("Helvetica", 9)
        for line in snapshot.get("lines", [])[:40]:
            page.drawString(20 * mm, y, _text(line.get("description"))[:55])
            page.drawString(105 * mm, y, _text(line.get("quantity")))
            page.drawString(125 * mm, y, _amount_text(line.get("unit_price")))
            page.drawString(160 * mm, y, _amount_text(line.get("line_total")))
            y -= 5 * mm
            if y < 35 * mm:
                page.showPage()
                y = height - 20 * mm

        y -= 5 * mm
        for additional in snapshot.get("additionals", [])[:20]:
            page.drawString(20 * mm, y, f"Adicional: {_text(additional.get('description'))}")
            page.drawRightString(width - 20 * mm, y, _amount_text(additional.get("total")))
            y -= 5 * mm

        y -= 8 * mm
        totals = snapshot.get("totals") or {}
        page.setFont("Helvetica-Bold", 10)
        page.drawRightString(width - 20 * mm, y, f"TOTAL {_amount_text(totals.get('total'), include_currency=True)}")
        y -= 10 * mm
        page.setFont("Helvetica", 9)
        conditions = snapshot.get("conditions", "")
        for offset in range(0, len(conditions), 100):
            page.drawString(20 * mm, y, conditions[offset : offset + 100])
            y -= 5 * mm

        if preview:
            page.saveState()
            page.setFont("Helvetica-Bold", 50)
            page.setFillGray(0.85)
            page.translate(width / 2, height / 2)
            page.rotate(45)
            page.drawCentredString(0, 0, "PREVIEW")
            page.restoreState()

        page.showPage()
        page.save()
        return buffer.getvalue()


reportlab_renderer = ReportLabRenderer()
