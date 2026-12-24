import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from reportlab.pdfgen import canvas

with tempfile.TemporaryDirectory() as d:
    png = Path(d) / "x.png"
    Image.new("RGB", (40, 40), "red").save(png)
    pdf = Path(d) / "x.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 750, "Jane Doe Python developer with five years of experience building services")
    c.drawImage(str(png), 72, 600, 40, 40)
    c.save()
    probe = (
        "import sys; from pathlib import Path; from app.utils.pdf import parse_pdf; "
        f"parse_pdf(Path(r'{pdf}').read_bytes()); "
        "print('decoder plugins loaded:', sorted(m for m in sys.modules if m.startswith('PIL.') and 'Plugin' in m)); "
        "print('PIL imported:', 'PIL' in sys.modules)"
    )
    print(subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=False).stdout)
