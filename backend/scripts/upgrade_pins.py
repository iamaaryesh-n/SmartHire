import re
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

REQ = Path(__file__).resolve().parents[1] / "requirements.txt"
names = [ln.split("==")[0] for ln in REQ.read_text().splitlines() if ln.strip()]
subprocess.check_call(
    [sys.executable, "-m", "pip", "install", "-U", "--upgrade-strategy", "eager", *names]
)
base = [n.split("[")[0] for n in names]
pinned = [f"{n}=={version(b)}" for n, b in zip(names, base)]
REQ.write_text("\n".join(pinned) + "\n")
print("\n".join(pinned))