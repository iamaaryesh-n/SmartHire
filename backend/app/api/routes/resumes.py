from fastapi import APIRouter, HTTPException, Response, UploadFile, status

from app.api.deps import LLM_LIMIT, UPLOAD_LIMIT, CurrentUser, DbDep, LlmDep
from app.core.config import get_settings
from app.models import Resume
from app.repositories import jobs as jobs_repo
from app.repositories import resumes as resumes_repo
from app.schemas.extraction import ResumeExtraction
from app.schemas.resume import ResumeDetail, ResumeOut
from app.services import storage
from app.services.extraction import ExtractionFailed, extract_resume
from app.utils.pdf import PdfRejected, parse_pdf

router = APIRouter(prefix="/jobs/{job_id}/resumes", tags=["resumes"])


def _require_job(db: DbDep, user: CurrentUser, job_id: int) -> None:
    if jobs_repo.get_for_owner(db, user.id, job_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")


def _require_resume(db: DbDep, user: CurrentUser, job_id: int, resume_id: int) -> Resume:
    r = resumes_repo.get(db, user.id, job_id, resume_id)
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    return r


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED, dependencies=UPLOAD_LIMIT)
def upload_resume(job_id: int, file: UploadFile, user: CurrentUser, db: DbDep) -> Resume:
    _require_job(db, user, job_id)
    limit = get_settings().max_upload_bytes
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File too large")
    try:
        parsed = parse_pdf(data)
    except PdfRejected as e:
        raise HTTPException(e.status_code, e.detail)
    display = (file.filename or "resume.pdf").replace("\\", "/").split("/")[-1][:200]
    stored = storage.save_pdf(data)
    try:
        return resumes_repo.create(
            db, user.id, job_id, display, stored, parsed.page_count, parsed.text
        )
    except Exception:
        storage.delete_files([stored])
        raise


@router.get("", response_model=list[ResumeOut])
def list_resumes(job_id: int, user: CurrentUser, db: DbDep) -> list[Resume]:
    _require_job(db, user, job_id)
    return resumes_repo.list_for_job(db, user.id, job_id)


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(job_id: int, resume_id: int, user: CurrentUser, db: DbDep) -> Resume:
    return _require_resume(db, user, job_id, resume_id)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(job_id: int, resume_id: int, user: CurrentUser, db: DbDep) -> Response:
    r = _require_resume(db, user, job_id, resume_id)
    name = r.stored_name
    resumes_repo.delete(db, r)
    storage.delete_files([name])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{resume_id}/extract", response_model=ResumeExtraction, dependencies=LLM_LIMIT)
def extract_one(
    job_id: int, resume_id: int, user: CurrentUser, db: DbDep, llm: LlmDep
) -> ResumeExtraction:
    r = _require_resume(db, user, job_id, resume_id)
    try:
        return extract_resume(db, llm, r)
    except ExtractionFailed:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Extraction failed")
