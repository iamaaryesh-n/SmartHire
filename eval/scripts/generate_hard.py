import argparse
import csv
import json
import random
import sys
import textwrap
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_data import ARCH, COLLEGES, COMPANIES, DEGREES, FIRST, LAST, VERBS  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
REF = date(2026, 1, 31)  # pinned "today", so Present roles have fixed ground truth
REF_IDX = REF.year * 12 + REF.month - 1
MON_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MON_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
            "October", "November", "December"]
# Spellings a resume might use. The last two are deliberately NOT in the app's alias map.
ALIAS_FORMS = {
    "JavaScript": "JS", "PostgreSQL": "Postgres", "Kubernetes": "k8s", "React": "ReactJS",
    "Node.js": "NodeJS", "TypeScript": "TS", "scikit-learn": "sklearn", "MongoDB": "Mongo",
    "AWS": "Amazon Web Services", "REST APIs": "RESTful APIs", "Tailwind CSS": "Tailwind",
    "TensorFlow": "TF", "PyTorch": "Torch",
}
ARCH_KEYS = ["backend_python", "data_ml", "frontend", "java_backend", "devops", "fullstack"]
Column = tuple[int, int, list[str]]  # x position, wrap width in characters, lines


def month_set(roles: list[tuple[int, int]]) -> set[int]:
    out: set[int] = set()
    for s, e in roles:
        out.update(range(s, e + 1))
    return out


def fmt_date(idx: int, style: int) -> str:
    y, m = divmod(idx, 12)
    return [f"{MON_ABBR[m]} {y}", f"{m + 1:02d}/{y}", f"{MON_FULL[m]} {y}"][style]


def range_text(start: int, end: int | None, style: int) -> str:
    sep = " to " if style == 2 else " - "
    return fmt_date(start, style) + sep + ("Present" if end is None else fmt_date(end, style))


def build_timeline(rng: random.Random, n_roles: int, present: bool, kind: str) -> list[tuple[int, int | None]]:
    """Newest role first. kind: none, overlap, or gap (applied between the two newest roles)."""
    cur_end = REF_IDX if present else REF_IDX - rng.randint(2, 12)
    roles: list[tuple[int, int | None]] = []
    for k in range(n_roles):
        start = cur_end - rng.randint(10, 40) + 1
        roles.append((start, None if (k == 0 and present) else cur_end))
        offset = 0
        if k == 0 and kind == "overlap":
            offset = rng.randint(3, 8)
        elif k == 0 and kind == "gap":
            offset = -rng.randint(3, 8)
        cur_end = start - 1 + offset
    return roles


def surface(rng: random.Random, skill: str, aliases_on: bool) -> str:
    alt = ALIAS_FORMS.get(skill)
    return alt if alt and aliases_on and rng.random() < 0.6 else skill


def build_one(rng: random.Random, name: str, flags: set[str]) -> tuple[list[str], float, list[Column]]:
    titles, pool, topic = ARCH[rng.choice(ARCH_KEYS)]
    chosen = rng.sample(pool, rng.randint(6, min(9, len(pool))))
    style = rng.randint(0, 2)
    kind = "overlap" if "overlap" in flags else "gap" if "gap" in flags else "none"
    roles = build_timeline(rng, rng.choice([2, 3, 4]), "present" in flags, kind)
    aliases_on = "aliases" in flags
    mentioned: set[str] = set()
    exp: list[str] = []
    for s, e in roles:
        exp.append(f"{rng.choice(titles)}, {rng.choice(COMPANIES)}, {range_text(s, e, style)}")
        for _ in range(2):
            used = rng.sample(chosen, 3)
            mentioned.update(used)
            a, b, c = (surface(rng, x, aliases_on) for x in used)
            exp.append(f"- {rng.choice(VERBS)} {topic} using {a}, {b} and {c}.")
    skills_lines: list[str] = []
    if "no_skills_section" not in flags:
        listed = rng.sample(chosen, rng.randint(5, len(chosen)))
        mentioned.update(listed)
        skills_lines = ["SKILLS", ", ".join(surface(rng, x, aliases_on) for x in listed)]
    deg, field = rng.choice(DEGREES)
    edu = ["EDUCATION", f"{deg}, {field}, {rng.choice(COLLEGES)}"]
    head = [f"{name} (synthetic sample)", rng.choice(titles)]
    resolved = [(s, REF_IDX if e is None else e) for s, e in roles]
    years = round(len(month_set(resolved)) / 12, 1)
    if "two_column" in flags:
        cols: list[Column] = [(40, 30, skills_lines + [""] + edu),
                              (230, 62, head + ["", "EXPERIENCE"] + exp)]
    else:
        cols = [(40, 100, head + ["", "EXPERIENCE"] + exp + [""] + skills_lines + [""] + edu)]
    return sorted(mentioned), years, cols


def write_pdf(path: Path, columns: list[Column]) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFont("Helvetica", 9)
    for x, width, lines in columns:
        y = 800
        for ln in lines:
            for seg in textwrap.wrap(ln, width) or [""]:
                c.drawString(x, y, seg)
                y -= 12
    c.save()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--split", choices=["dev", "heldout"], default="dev")
    args = ap.parse_args()
    folder, prefix, seed, n, label_file = (
        ("heldout", "t", 20261220, 36, "resume_labels_heldout.csv") if args.split == "heldout"
        else ("hard", "h", 7, 24, "resume_labels_hard.csv"))
    out, lab = DATA / folder, DATA / "labels"
    if out.exists() and any(out.glob(f"{prefix}*.pdf")) and not args.force:
        raise SystemExit(f"{folder} set already generated. Use --force to regenerate.")
    out.mkdir(parents=True, exist_ok=True)
    lab.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    names = [f"{f} {l}" for f in FIRST for l in LAST]
    rng.shuffle(names)
    rows: list[list[str]] = []
    counts: dict[str, int] = {}
    for i in range(n):
        flags: set[str] = set()
        for bit, flag in ((1, "two_column"), (2, "aliases"), (4, "present"), (8, "no_skills_section")):
            if i & bit:
                flags.add(flag)
        if i % 3 == 1:
            flags.add("overlap")
        if i % 3 == 2:
            flags.add("gap")
        rid = f"{prefix}{i + 1:02d}"
        skills, years, cols = build_one(rng, names[i], flags)
        write_pdf(out / f"{rid}.pdf", cols)
        rows.append([rid, ";".join(skills), str(years), ";".join(sorted(flags))])
        for f in flags:
            counts[f] = counts.get(f, 0) + 1
    with (lab / label_file).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["resume_id", "skills", "years_experience", "features"])
        w.writerows(rows)
    (out / "meta.json").write_text(json.dumps({"reference_date": REF.isoformat()}))
    print(f"Generated {n} {folder} resumes. Feature counts:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
