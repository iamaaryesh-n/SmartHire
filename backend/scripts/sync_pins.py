import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

REQ = Path(__file__).resolve().parents[1] / "requirements.txt"
subprocess.check_call([sys.executable, "-m", "pip", "install", "langgraph"])
names = [ln.split("==")[0] for ln in REQ.read_text().splitlines() if ln.strip()]
if "langgraph" not in names:
    names.append("langgraph")
pinned = [f"{n}=={version(n.split('[')[0])}" for n in names]  # pins what is installed, upgrades nothing
REQ.write_text("\n".join(pinned) + "\n")
print("\n".join(pinned))
