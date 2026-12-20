import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metrics as m  # noqa: E402  (also puts backend/ on sys.path)
from app.utils.pdf import parse_pdf  # noqa: E402

ROOT = HERE.parent
labels = m.load_labels(ROOT / "data" / "labels")
run = json.loads(sorted((ROOT / "results").glob("run_*.json"))[-1].read_text())
for rid in sys.argv[1:]:
    folder = "hard" if rid.startswith("h") else "resumes"
    x = run["extractions"][rid]
    p, g = m._keys(x["skills"]), m._keys(labels["skills"][rid])
    print(f"=== {rid}: years {x['years_experience']} vs truth {labels['years'][rid]}")
    print("missed:", sorted(g - p), "| extra:", sorted(p - g))
    print("extracted:", x["skills"])
    print(parse_pdf((ROOT / "data" / folder / f"{rid}.pdf").read_bytes()).text[:2500])
