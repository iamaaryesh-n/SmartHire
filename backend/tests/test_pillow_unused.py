import subprocess
import sys

from tests.pdf_factory import make_pdf


def test_pdf_parsing_never_loads_pillow() -> None:
    code = ("import sys; from app.utils.pdf import parse_pdf; "
            "parse_pdf(sys.stdin.buffer.read()); "
            "sys.exit(1 if 'PIL' in sys.modules else 0)")
    r = subprocess.run([sys.executable, "-c", code], input=make_pdf(), capture_output=True, check=False)
    assert r.returncode == 0, "PDF parsing imported Pillow: " + r.stderr.decode()[-300:]
