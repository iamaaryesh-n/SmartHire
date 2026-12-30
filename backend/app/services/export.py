import csv
import io
import re
from datetime import date

from app.schemas.ranking import RankedCandidate

BOM = "\ufeff"  # lets Excel detect UTF-8
_TRIGGERS = ("=", "+", "-", "@", "\t", "\r")
HEADER = ["Rank", "Candidate name", "Email", "Phone", "File", "Score (0-100)", "Skills match %",
          "Profile match %", "Experience fit %", "Years of experience", "Matched required",
          "Missing required", "Matched preferred", "Explanation"]


def safe_cell(value: object) -> str:
    """Neutralize spreadsheet formulas: cells that start with = + - @ are prefixed with a quote."""
    s = ("" if value is None else str(value)).replace("\x00", "")
    return "'" + s if s.startswith(_TRIGGERS) else s


def _pct(v: float) -> int:
    return round(v * 100)


def candidates_to_csv(rows: list[RankedCandidate]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(HEADER)
    for c in rows:
        w.writerow([
            c.rank, safe_cell(c.candidate_name), safe_cell(c.email), safe_cell(c.phone),
            safe_cell(c.display_name), c.score, _pct(c.breakdown.skills), _pct(c.breakdown.semantic),
            _pct(c.breakdown.experience), c.years_experience,
            safe_cell("; ".join(c.matched_required)), safe_cell("; ".join(c.missing_required)),
            safe_cell("; ".join(c.matched_preferred)), safe_cell(c.explanation),
        ])
    return BOM + buf.getvalue()


def export_filename(title: str, today: date) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "job"
    return f"smarthire_{slug}_{today.isoformat()}.csv"
