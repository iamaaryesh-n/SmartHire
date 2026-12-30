import shutil
from pathlib import Path

from reportlab.pdfgen import canvas

out = Path(__file__).resolve().parents[2] / "eval" / "data" / "samples"
out.mkdir(parents=True, exist_ok=True)
lines = [
    "Priya Sharma",
    "Email: priya.sharma@example.com | Phone: +91 98765 43210",
    "Backend Engineer",
    "EXPERIENCE",
    "Backend Engineer, Acme Corp, Jan 2021 - Dec 2024",
    "- Built REST APIs using Python, FastAPI and PostgreSQL.",
    "SKILLS",
    "Python, FastAPI, PostgreSQL, Docker, Git",
]
c = canvas.Canvas(str(out / "contact_test.pdf"))
c.setFont("Helvetica", 10)
y = 800
for ln in lines:
    c.drawString(40, y, ln)
    y -= 16
c.save()
shutil.copy(out / "contact_test.pdf", out / "=SUM(1+1).pdf")
print("Created contact_test.pdf and =SUM(1+1).pdf in", out)
