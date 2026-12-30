import re

from app.services.skills import is_protected

EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")
URL = re.compile(r"(?:https?://|www\.)\S+|\b(?:linkedin|github|gitlab|twitter|behance|medium)\.com/\S*", re.I)
PHONE = re.compile(r"(?<![\w/])[+(]?\d[\d\-. ()]{8,}\d(?![\w/])")
YEARS_ONLY = re.compile(r"(?:(?:19|20)\d{2}[\s.\-]*)+")
NAME_WORD = re.compile(r"[A-Z][A-Za-z'\u2019\-.]+")
SECTION_WORDS = {"SKILLS", "EDUCATION", "EXPERIENCE", "SUMMARY", "PROFILE", "PROJECTS", "CERTIFICATIONS",
                 "RESUME", "CONTACT", "OBJECTIVE", "WORK", "HISTORY"}
TITLE_WORDS = {"engineer", "developer", "architect", "analyst", "scientist", "manager", "administrator",
               "consultant", "intern", "designer", "specialist", "lead", "resume", "curriculum", "vitae",
               "cv", "profile", "summary", "objective", "director", "officer"}


def _phone(m: re.Match[str]) -> str:
    s = m.group(0)
    digits = re.sub(r"\D", "", s)
    if not 10 <= len(digits) <= 13 or YEARS_ONLY.fullmatch(s):
        return s  # not a phone number, e.g. a run of years
    return "[PHONE]"


def _word(s: str) -> str:
    return r"(?<![A-Za-z0-9])" + re.escape(s) + r"(?![A-Za-z0-9])"


def find_name(text: str) -> list[str]:
    """Name tokens from one of the first three lines, or [] when nothing looks like a name."""
    for line in text.splitlines()[:3]:
        core = re.sub(r"\s*\(.*?\)\s*$", "", line.strip())
        words = [w for w in core.split() if w.upper() not in SECTION_WORDS]
        if not 2 <= len(words) <= 4:
            continue
        if any(w.lower().strip(".,") in TITLE_WORDS for w in words):
            continue
        if all(is_protected(w) for w in words):
            continue
        if all(NAME_WORD.fullmatch(w) for w in words):
            return words
    return []


def redact(text: str) -> str:
    out = EMAIL.sub("[EMAIL]", text)
    out = URL.sub("[URL]", out)
    out = PHONE.sub(_phone, out)
    tokens = find_name(text)
    if tokens:
        out = re.sub(_word(" ".join(tokens)), "[CANDIDATE]", out, flags=re.I)
        for t in tokens:
            if len(t) >= 3 and not is_protected(t):
                out = re.sub(_word(t), "[CANDIDATE]", out, flags=re.I)
    return out


def contact_info(text: str) -> tuple[str | None, str | None, str | None]:
    """(name, email, phone) guessed from stored resume text. Heuristic; shown only to the owner."""
    name = " ".join(find_name(text)) or None
    email = EMAIL.search(text)
    phone = next((m.group(0).strip() for m in PHONE.finditer(text) if _phone(m) == "[PHONE]"), None)
    return name, (email.group(0) if email else None), phone
