from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resume


def list_for_job(db: Session, owner_id: int, job_id: int) -> list[Resume]:
    q = select(Resume).where(Resume.owner_id == owner_id, Resume.job_id == job_id)
    return list(db.scalars(q.order_by(Resume.id)))


def get(db: Session, owner_id: int, job_id: int, resume_id: int) -> Resume | None:
    return db.scalar(
        select(Resume).where(
            Resume.id == resume_id, Resume.job_id == job_id, Resume.owner_id == owner_id
        )
    )


def create(
    db: Session, owner_id: int, job_id: int, display_name: str, stored_name: str,
    page_count: int, text: str,
) -> Resume:
    r = Resume(
        owner_id=owner_id, job_id=job_id, display_name=display_name,
        stored_name=stored_name, page_count=page_count, text=text,
    )
    db.add(r)
    db.commit()
    return r


def delete(db: Session, resume: Resume) -> None:
    db.delete(resume)
    db.commit()


def stored_names_for_job(db: Session, job_id: int) -> list[str]:
    return list(db.scalars(select(Resume.stored_name).where(Resume.job_id == job_id)))


def stored_names_for_owner(db: Session, owner_id: int) -> list[str]:
    return list(db.scalars(select(Resume.stored_name).where(Resume.owner_id == owner_id)))
