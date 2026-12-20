import re
from datetime import date

from app.schemas.extraction import Role

_YM = re.compile(r"^(\d{4})-(\d{1,2})$")
_NOW = {"present", "current", "now", "today"}


def _month_index(s: str, today: date) -> int | None:
    s = s.strip().lower()
    if s in _NOW:
        return today.year * 12 + today.month - 1
    m = _YM.match(s)
    if not m:
        return None
    year, month = int(m.group(1)), int(m.group(2))
    if not (1950 <= year <= 2100 and 1 <= month <= 12):
        return None
    return year * 12 + month - 1


def years_from_roles(roles: list[Role], today: date) -> float | None:
    """Distinct calendar months covered by roles / 12. None when no role has usable dates."""
    cap = today.year * 12 + today.month - 1
    covered: set[int] = set()
    for r in roles:
        a, b = _month_index(r.start, today), _month_index(r.end, today)
        if a is None or b is None or b < a:
            continue
        covered.update(range(a, min(b, cap) + 1))
    return round(min(len(covered) / 12, 60.0), 1) if covered else None
