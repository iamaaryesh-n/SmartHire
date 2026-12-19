import io
from dataclasses import dataclass

import pdfplumber

from app.core.config import get_settings


class PdfRejected(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass
class ParsedPdf:
    text: str
    page_count: int


def parse_pdf(data: bytes) -> ParsedPdf:
    s = get_settings()
    if not data.startswith(b"%PDF-"):
        raise PdfRejected(415, "Only PDF files are accepted")
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            n = len(pdf.pages)
            if n > s.max_pdf_pages:
                raise PdfRejected(422, f"PDF exceeds {s.max_pdf_pages} pages")
            text = "\n".join((p.extract_text() or "") for p in pdf.pages)
    except PdfRejected:
        raise
    except Exception:
        raise PdfRejected(422, "Could not read PDF")
    text = text.replace("\x00", "").strip()
    if len(text) < 50:
        raise PdfRejected(422, "No extractable text (scanned PDFs are unsupported)")
    return ParsedPdf(text=text[: s.max_resume_chars], page_count=n)
