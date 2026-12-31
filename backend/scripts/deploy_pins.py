import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

REQ = Path(__file__).resolve().parents[1] / "requirements.txt"
DROP = {"torch", "transformers", "sentence-transformers"}
ADD = ["fastembed", "psycopg[binary]"]

subprocess.check_call([sys.executable, "-m", "pip", "install", *ADD])
names = [ln.split("==")[0] for ln in REQ.read_text().splitlines() if ln.strip()]
names = [n for n in names if n not in DROP]
names += [n for n in ADD if n not in names]
pinned = [f"{n}=={version(n.split('[')[0])}" for n in names]
REQ.write_text("\n".join(pinned) + "\n")
print("\n".join(pinned))
