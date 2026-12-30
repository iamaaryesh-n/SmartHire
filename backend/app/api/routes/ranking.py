from datetime import date

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.api.deps import LLM_LIMIT, CurrentUser, DbDep, EmbedDep, LlmDep
from app.repositories import jobs as jobs_repo
from app.schemas.ranking import RankingOut
from app.services.export import candidates_to_csv, export_filename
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


class ExportIn(BaseModel):
    resume_ids: list[int] | None = Field(default=None, max_length=1000)


@router.post("/export", dependencies=LLM_LIMIT)
def export_csv(
    job_id: int, body: ExportIn, user: CurrentUser, db: DbDep, llm: LlmDep, embedder: EmbedDep
) -> Response:
    job = jobs_repo.get_for_owner(db, user.id, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    try:
        out = rank_job(db, llm, embedder, job, False)
    except ExtractionFailed:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Job extraction failed")
    wanted = None if body.resume_ids is None else set(body.resume_ids)
    rows = [c for c in out.ranked if wanted is None or c.resume_id in wanted]
    return Response(
        content=candidates_to_csv(rows).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{export_filename(job.title, date.today())}"'},
    )
