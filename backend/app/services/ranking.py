import logging
import re

import numpy as np
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)
try:
    import faiss
except ImportError as e:  # e.g. a compiled library blocked by an Application Control policy
    logger.warning("faiss unavailable, using exact numpy search: %s", e)
    faiss = None  # type: ignore[assignment]

from app.core.config import get_settings
from app.models import Job, Resume
from app.repositories import resumes as resumes_repo
from app.schemas.extraction import JobExtraction, ResumeExtraction
from app.schemas.ranking import Breakdown, Evidence, FailedResume, RankedCandidate, RankingOut, RequirementOut
from app.services.embeddings import Embedder
from app.services.extraction import ExtractionFailed, extract_job, extract_resume
from app.services.llm import LLMProvider
from app.services.redact import contact_info
from app.services.skills import canonical as skill_key
from app.services.skills import expand_with_parents, surface_forms


def experience_fit(years: float, min_years: float) -> float:
    return 1.0 if min_years <= 0 else min(years / min_years, 1.0)


def _degree_only(e: str) -> str:
    parts = [p.strip() for p in e.split(",")]
    return ", ".join(parts[:2]) if len(parts) >= 3 else e  # drop the institution


def resume_profile(x: ResumeExtraction) -> str:
    return (f"Titles: {', '.join(x.titles)}. Skills: {', '.join(x.skills)}. "
            f"Education: {', '.join(_degree_only(e) for e in x.education)}.")


def job_profile(x: JobExtraction) -> str:
    alts = [a for g in x.required_groups for a in g.any_of]
    return (f"Titles: {', '.join(x.titles)}. "
            f"Skills: {', '.join(x.required_skills + alts + x.preferred_skills)}. "
            f"Education: {', '.join(x.education)}.")


def _coverage(wanted: list[str], have: set[str]) -> tuple[float, list[str], list[str]]:
    seen: set[str] = set()
    uniq: list[str] = []
    for s in wanted:
        k = skill_key(s)
        if k and k not in seen:
            seen.add(k)
            uniq.append(s)
    matched = [s for s in uniq if skill_key(s) in have]
    missing = [s for s in uniq if skill_key(s) not in have]
    return (len(matched) / len(uniq) if uniq else 1.0), matched, missing


def evidence_snippets(text: str, skills: list[str], limit: int = 3) -> list[Evidence]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    out: list[Evidence] = []
    for sk in skills:
        pats = [
            re.compile(r"(?<![A-Za-z0-9])" + re.escape(f) + r"(?![A-Za-z0-9])", re.I)
            for f in surface_forms(sk)
        ]
        hit = next((ln for ln in lines for p in pats if p.search(ln)), None)
        if hit:
            out.append(Evidence(skill=sk, snippet=hit[:200]))
        if len(out) >= limit:
            break
    return out


def _explain(req_total: int, req_m: list[str], req_x: list[str], pref_m: list[str],
             years: float, min_years: float) -> str:
    parts: list[str] = []
    if req_total:
        parts.append(f"Matches {len(req_m)}/{req_total} required skills"
                     + (f" ({', '.join(req_m)})." if req_m else "."))
    if req_x:
        parts.append(f"Missing: {', '.join(req_x)}.")
    if pref_m:
        parts.append(f"Preferred skills present: {', '.join(pref_m)}.")
    need = f" vs {min_years:g} required" if min_years > 0 else ""
    parts.append(f"{years:g} year{'' if years == 1 else 's'} of experience{need}.")
    return " ".join(parts)


def _resume_vectors(
    db: Session, embedder: Embedder, ready: list[tuple[Resume, ResumeExtraction]]
) -> np.ndarray:
    missing = [
        i for i, (r, _) in enumerate(ready)
        if r.embedding is None or len(r.embedding) != embedder.dim * 4
    ]
    if missing:
        new = embedder.embed([resume_profile(ready[i][1]) for i in missing])
        for i, v in zip(missing, new):
            ready[i][0].embedding = np.asarray(v, dtype=np.float32).tobytes()
        db.commit()
    stacked = np.stack([np.frombuffer(r.embedding or b"", dtype=np.float32) for r, _ in ready])
    return np.ascontiguousarray(stacked, dtype=np.float32)


def _requirements(jx: JobExtraction, have: set[str]) -> tuple[float, list[str], list[str], list[str]]:
    """One entry per requirement: a single skill, or one group satisfied by any alternative."""
    matched: list[str] = []
    missing: list[str] = []
    flat: list[str] = []
    seen: set[str] = set()
    for s in jx.required_skills:
        k = skill_key(s)
        if not k or k in seen:
            continue
        seen.add(k)
        if k in have:
            matched.append(s)
            flat.append(s)
        else:
            missing.append(s)
    for g in jx.required_groups:
        alts = list(dict.fromkeys(g.any_of))
        hit = [a for a in alts if skill_key(a) in have]
        if hit:
            matched.append(" / ".join(hit[:3]))
            flat += hit[:3]
        else:
            missing.append("one of: " + ", ".join(alts[:6]) + ("…" if len(alts) > 6 else ""))
    total = len(matched) + len(missing)
    return (len(matched) / total if total else 1.0), matched, missing, flat


def _similarities(vecs: np.ndarray, query: np.ndarray, dim: int) -> dict[int, float]:
    """Exact inner-product search: FAISS when available, the identical NumPy computation otherwise."""
    if faiss is not None:
        index = faiss.IndexFlatIP(dim)
        index.add(vecs)
        sims, ids = index.search(query, len(vecs))
        return {int(i): float(s) for s, i in zip(sims[0], ids[0])}
    return {i: float(s) for i, s in enumerate(vecs @ query[0])}


def requirement_defs(jx: JobExtraction) -> list[tuple[str, list[str]]]:
    """Stable (label, alternatives) pairs: single skills first, then groups. Mirrors _requirements."""
    out: list[tuple[str, list[str]]] = []
    seen: set[str] = set()
    for s in jx.required_skills:
        k = skill_key(s)
        if k and k not in seen:
            seen.add(k)
            out.append((s, [s]))
    for g in jx.required_groups:
        alts = list(dict.fromkeys(g.any_of))
        if alts:
            label = " / ".join(alts[:3]) + (f" +{len(alts) - 3}" if len(alts) > 3 else "")
            out.append((label, alts))
    return out


def requirement_hits(defs: list[tuple[str, list[str]]], have: set[str]) -> list[bool]:
    return [any(skill_key(a) in have for a in alts) for _, alts in defs]


def requirement_outs(jx: JobExtraction) -> list[RequirementOut]:
    return [RequirementOut(label=label, options=alts) for label, alts in requirement_defs(jx)]


def score_candidates(
    db: Session, embedder: Embedder, jx: JobExtraction, ready: list[tuple[Resume, ResumeExtraction]]
) -> list[RankedCandidate]:
    if not ready:
        return []
    sim_by_pos = _similarities(_resume_vectors(db, embedder, ready),
                               embedder.embed([job_profile(jx)]), embedder.dim)

    s = get_settings()
    wsum = s.weight_semantic + s.weight_skills + s.weight_experience
    out: list[RankedCandidate] = []
    defs = requirement_defs(jx)
    for pos, (r, rx) in enumerate(ready):
        name, email, phone = contact_info(r.text)
        have = expand_with_parents({k for k in map(skill_key, rx.skills) if k})
        req_cov, req_m, req_x, req_flat = _requirements(jx, have)
        pref_cov, pref_m, _ = _coverage(jx.preferred_skills, have)
        skill = req_cov if not jx.preferred_skills else 0.8 * req_cov + 0.2 * pref_cov
        sim = max(0.0, min(1.0, sim_by_pos[pos]))
        exp = experience_fit(rx.years_experience, jx.min_years_experience)
        total = (s.weight_semantic * sim + s.weight_skills * skill
                 + s.weight_experience * exp) / wsum
        out.append(RankedCandidate(
            rank=0, resume_id=r.id, display_name=r.display_name, score=round(100 * total, 1),
            breakdown=Breakdown(semantic=round(sim, 3), skills=round(skill, 3),
                                experience=round(exp, 3)),
            matched_required=req_m, missing_required=req_x, matched_preferred=pref_m,
            years_experience=rx.years_experience,
            explanation=_explain(len(req_m) + len(req_x), req_m, req_x, pref_m,
                                 rx.years_experience, jx.min_years_experience),
            evidence=evidence_snippets(r.text, req_flat + pref_m),
            candidate_name=name, email=email, phone=phone,
            requirements_met=requirement_hits(defs, have),
        ))
    out.sort(key=lambda c: (-c.score, c.resume_id))
    for i, c in enumerate(out, 1):
        c.rank = i
    return out
