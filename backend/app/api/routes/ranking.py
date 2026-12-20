from fastapi import APIRouter, HTTPException, status

from app.api.deps import LLM_LIMIT, CurrentUser, DbDep, EmbedDep, LlmDep
from app.repositories import jobs as jobs_repo
from app.schemas.ranking import RankingOut
from app.services.extraction import ExtractionFailed
from app.services.workflows import rank_job

router = APIRouter(prefix="/jobs/{job_id}", tags=["ranking"])


@router.post("/rank", response_model=RankingOut, dependencies=LLM_LIMIT)
def rank(
    job_id: int, user: CurrentUser, db: DbDep, llm: LlmDep, embedder: EmbedDep, summaries: bool = False
) -> RankingOut:
    job = jobs_repo.get_for_owner(db, user.id, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    try:
        return rank_job(db, llm, embedder, job, summaries)
    except ExtractionFailed:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Job extraction failed")
