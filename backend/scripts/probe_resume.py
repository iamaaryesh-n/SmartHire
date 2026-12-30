from pathlib import Path

from app.services.extraction import extract_from_text
from app.services.llm import get_provider
from app.services.redact import redact
from app.services.resume_graph import supported
from app.utils.pdf import parse_pdf

pdf = Path(__file__).resolve().parents[2] / "eval" / "data" / "samples" / "contact_test.pdf"
text = redact(parse_pdf(pdf.read_bytes()).text)
x = extract_from_text(get_provider(), text)
print("skills from the model:", x.skills)
print("not found in the text (the verifier drops these):", [s for s in x.skills if not supported(s, text)])
print("years:", x.years_experience)
