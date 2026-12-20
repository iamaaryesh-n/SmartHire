import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import metrics  # noqa: E402

DATA, RESULTS = HERE.parent / "data", HERE.parent / "results"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--delay", type=float, default=4.0, help="seconds between LLM calls (rate limits)")
    ap.add_argument("--skip-run", action="store_true", help="recompute metrics from the latest saved run")
    ap.add_argument("--sets", default="easy,hard,heldout,prose", help="comma-separated subset to run")
    args = ap.parse_args()
    if Path.cwd().name != "backend":
        sys.exit("Run this from the backend folder: python ..\\eval\\scripts\\run_all.py")

    try:  # fail fast, before spending LLM calls
        labels = metrics.load_labels(DATA / "labels")
    except metrics.LabelError as e:
        sys.exit(f"Labels not ready: {e}")
    manifest = json.loads((DATA / "injection_manifest.json").read_text())
    RESULTS.mkdir(exist_ok=True)

    if args.skip_run:
        runs = sorted(RESULTS.glob("run_*.json"))
        if not runs:
            sys.exit("No saved run found; run without --skip-run first.")
        results = json.loads(runs[-1].read_text())
        print("Using", runs[-1].name)
    else:
        import pipeline

        results = pipeline.run(args.delay, not args.no_rank, tuple(args.sets.split(",")))
        stamp = results["meta"]["timestamp"].replace(":", "").replace("-", "")[:15]
        (RESULTS / f"run_{stamp}.json").write_text(json.dumps(results, indent=2))

    try:
        out = metrics.compute_all(results, labels, manifest)
    except metrics.LabelError as e:
        sys.exit(f"Labels not ready: {e}")
    (RESULTS / "metrics.json").write_text(json.dumps(out, indent=2))
    report = metrics.render_report(out)
    (RESULTS / "report.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
