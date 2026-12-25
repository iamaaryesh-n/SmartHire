import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401
from app.core.config import get_settings  # noqa: E402
from app.core.database import Base  # noqa: E402
from app.models import Job, Resume, User  # noqa: E402
from app.services.embeddings import get_embedder  # noqa: E402
from app.services.extraction import EXTRACTION_VERSION, ExtractionFailed, extract_resume  # noqa: E402
from app.services.llm import get_provider  # noqa: E402
from app.services.workflows import rank_job  # noqa: E402
from app.utils.pdf import parse_pdf  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"


def load_jds() -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    for p in sorted((DATA / "jds").glob("jd*.txt")):
        head, _, body = p.read_text(encoding="utf-8").partition("\n")
        out[p.stem] = (head.removeprefix("Title:").strip(), body.strip())
    return out


def run(delay: float, rank: bool = True, sets: tuple[str, ...] = ("easy", "hard", "heldout", "prose")) -> dict[str, Any]:
    s = get_settings()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    user = User(email="eval@example.com", password_hash="x")
    db.add(user)
    db.commit()

    llm, embedder = get_provider(), get_embedder()
    embedder.embed(["warm up"])  # model load is a startup cost, excluded from timings
    jds = load_jds()
    meta_path = DATA / "hard" / "meta.json"
    if meta_path.exists():
        s.reference_date = json.loads(meta_path.read_text())["reference_date"]
    folders = {"easy": ("resumes", "r*.pdf"), "hard": ("hard", "h*.pdf"),
               "heldout": ("heldout", "t*.pdf"), "prose": ("prose", "p*.pdf")}
    files = [p for k in sets for p in sorted((DATA / folders[k][0]).glob(folders[k][1]))]
    texts = {p.stem: parse_pdf(p.read_bytes()).text for p in files}

    scratch = Job(owner_id=user.id, title="scratch", description="x" * 20)
    db.add(scratch)
    db.commit()
    extractions: dict[str, dict[str, Any]] = {}
    ext_secs: dict[str, float] = {}
    failed: list[str] = []
    resume_objs: dict[str, Resume] = {}
    for i, (rid, text) in enumerate(texts.items()):
        r = Resume(owner_id=user.id, job_id=scratch.id, display_name=rid, stored_name=f"{rid}.pdf",
                   page_count=1, text=text)
        db.add(r)
        db.commit()
        resume_objs[rid] = r
        if i:
            time.sleep(delay)  # rate-limit spacing, deliberately outside the timer
        t0 = time.perf_counter()
        try:
            extractions[rid] = extract_resume(db, llm, r).model_dump()
        except ExtractionFailed:
            failed.append(rid)
        ext_secs[rid] = time.perf_counter() - t0
        print(f"extracted {rid} ({'FAILED' if rid in failed else 'ok'})", flush=True)

    first_pass_failed = list(failed)
    for rid in first_pass_failed:
        time.sleep(delay * 3)
        try:
            extractions[rid] = extract_resume(db, llm, resume_objs[rid]).model_dump()
            failed.remove(rid)
            print(f"retried {rid} (ok)", flush=True)
        except ExtractionFailed:
            print(f"retried {rid} (FAILED again)", flush=True)

    rankings: dict[str, list[dict[str, Any]]] = {}
    rank_secs: dict[str, float] = {}
    jd_extractions: dict[str, Any] = {}
    for jd_id, (title, desc) in jds.items():
        job = Job(owner_id=user.id, title=title, description=desc)
        db.add(job)
        db.commit()
        for rid, x in extractions.items():
            db.add(Resume(owner_id=user.id, job_id=job.id, display_name=rid,
                          stored_name=f"{jd_id}-{rid}.pdf", page_count=1, text=texts[rid],
                          extraction={**x, "_v": EXTRACTION_VERSION}))
        db.commit()
        t0 = time.perf_counter()
        out = rank_job(db, llm, embedder, job)  # includes JD extraction, embedding, FAISS, scoring
        rank_secs[jd_id] = time.perf_counter() - t0
        rankings[jd_id] = [{"resume": c.display_name, "score": c.score} for c in out.ranked]
        jd_extractions[jd_id] = job.extraction
        print(f"ranked {jd_id}", flush=True)

    model = s.gemini_model if s.llm_provider == "gemini" else s.groq_model
    return {
        "meta": {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "llm": f"{s.llm_provider}/{model}", "embedding_model": s.embedding_model,
            "n_resumes": len(texts), "failed_extractions": failed, "first_pass_failures": first_pass_failed,
            "weights": [s.weight_semantic, s.weight_skills, s.weight_experience],
            "reference_date": s.reference_date,
        },
        "extractions": extractions, "extract_seconds": ext_secs,
        "jd_extractions": jd_extractions, "rankings": rankings, "rank_seconds": rank_secs,
    }
