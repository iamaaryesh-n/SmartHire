from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import LLM_LIMIT, CurrentUser, DbDep, LlmDep
from app.models import Job
from app.repositories import jobs as jobs_repo
from app.repositories import resumes as resumes_repo
from app.schemas.extraction import JobExtraction
from app.schemas.job import JobIn, JobOut
from app.services import storage
from app.services.extraction import ExtractionFailed, extract_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _owned_or_404(db: DbDep, user: CurrentUser, job_id: int) -> Job:
    job = jobs_repo.get_for_owner(db, user.id, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(body: JobIn, user: CurrentUser, db: DbDep) -> Job:
    return jobs_repo.create(db, user.id, body.title, body.description)


@router.get("", response_model=list[JobOut])
def list_jobs(user: CurrentUser, db: DbDep) -> list[Job]:
    return jobs_repo.list_for_owner(db, user.id)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, user: CurrentUser, db: DbDep) -> Job:
    return _owned_or_404(db, user, job_id)


@router.put("/{job_id}", response_model=JobOut)
def update_job(job_id: int, body: JobIn, user: CurrentUser, db: DbDep) -> Job:
    return jobs_repo.update(db, _owned_or_404(db, user, job_id), body.title, body.description)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, user: CurrentUser, db: DbDep) -> Response:
    job = _owned_or_404(db, user, job_id)
    names = resumes_repo.stored_names_for_job(db, job.id)
    jobs_repo.delete(db, job)
    storage.delete_files(names)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{job_id}/extract", response_model=JobExtraction, dependencies=LLM_LIMIT)
def extract_job_route(job_id: int, user: CurrentUser, db: DbDep, llm: LlmDep) -> JobExtraction:
    job = _owned_or_404(db, user, job_id)
    try:
        return extract_job(db, llm, job)
    except ExtractionFailed:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Extraction failed")
