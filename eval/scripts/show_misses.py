import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics as m  # noqa: E402

R = Path(__file__).resolve().parents[1]
labels = m.load_labels(R / "data" / "labels")
run = json.loads(sorted((R / "results").glob("run_*.json"))[-1].read_text())
for rid, x in run["extractions"].items():
    p, g = m._keys(x["skills"]), m._keys(labels["skills"][rid])
    if g - p or p - g:
        print(rid, "missed:", sorted(g - p), "extra:", sorted(p - g))
