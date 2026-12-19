import io

from reportlab.pdfgen import canvas

DEFAULT = "Jane Doe Python developer with five years of experience building FastAPI services"


def make_pdf(pages: int = 1, text: str = DEFAULT) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i in range(pages):
        c.drawString(72, 750, f"{text} page {i}")
        c.showPage()
    c.save()
    return buf.getvalue()
