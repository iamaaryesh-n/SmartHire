from typing import Any, Callable, TypedDict

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Job
from app.repositories import resumes as resumes_repo
from app.schemas.extraction import JobExtraction, ResumeExtraction
from app.schemas.ranking import FailedResume, RankedCandidate, RankingOut
from app.services import lg
from app.services.embeddings import Embedder
from app.services.extraction import ExtractionFailed, extract_job, extract_resume
from app.services.llm import LLMProvider
from app.services.ranking import requirement_outs, score_candidates
from app.services.summary import summarize


class RankState(TypedDict, total=False):
    jx: JobExtraction
    ready: list[tuple[Any, ResumeExtraction]]
    failed: list[FailedResume]
    ranked: list[RankedCandidate]
    summaries: bool


Nodes = dict[str, Callable[[RankState], Any]]


def _nodes(db: Session, llm: LLMProvider, embedder: Embedder, job: Job) -> Nodes:
    def n_job(state: RankState) -> dict[str, Any]:
        return {"jx": extract_job(db, llm, job)}

    def n_resumes(state: RankState) -> dict[str, Any]:
        ready: list[tuple[Any, ResumeExtraction]] = []
        failed: list[FailedResume] = []
        for r in resumes_repo.list_for_job(db, job.owner_id, job.id):
            try:
                ready.append((r, extract_resume(db, llm, r)))
            except ExtractionFailed:
                failed.append(FailedResume(resume_id=r.id, display_name=r.display_name))
        return {"ready": ready, "failed": failed}

    def n_score(state: RankState) -> dict[str, Any]:
        return {"ranked": score_candidates(db, embedder, state["jx"], state["ready"])}

    def n_summarize(state: RankState) -> dict[str, Any]:
        ranked = state["ranked"]
        for c in ranked[: get_settings().summary_top_n]:
            c.summary = summarize(llm, c, state["jx"])
        return {"ranked": ranked}

    def route(state: RankState) -> str:
        return "summarize" if state.get("summaries") and state.get("ranked") else "done"

    return {"extract_job": n_job, "extract_resumes": n_resumes, "score": n_score,
            "summarize": n_summarize, "route": route}


def build_graph(db: Session, llm: LLMProvider, embedder: Embedder, job: Job) -> Any:
    n = _nodes(db, llm, embedder, job)
    g = lg.StateGraph(RankState)
    for name in ("extract_job", "extract_resumes", "score", "summarize"):
        g.add_node(name, n[name])
    g.add_edge(lg.START, "extract_job")
    g.add_edge("extract_job", "extract_resumes")
    g.add_edge("extract_resumes", "score")
    g.add_conditional_edges("score", n["route"], {"summarize": "summarize", "done": lg.END})
    g.add_edge("summarize", lg.END)
    return g.compile()


def rank_job(db: Session, llm: LLMProvider, embedder: Embedder, job: Job,
             summaries: bool = False) -> RankingOut:
    state: RankState = {"summaries": summaries}
    if lg.HAS_LANGGRAPH:
        state = build_graph(db, llm, embedder, job).invoke(state)
    else:
        n = _nodes(db, llm, embedder, job)
        for step in ("extract_job", "extract_resumes", "score"):
            state.update(n[step](state))
        if n["route"](state) == "summarize":
            state.update(n["summarize"](state))
    jx = state.get("jx")
    return RankingOut(ranked=state.get("ranked", []), failed=state.get("failed", []),
                      requirements=requirement_outs(jx) if jx else [])
