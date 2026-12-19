from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Job


# Every query is scoped by owner_id: this is the data-isolation boundary.
def list_for_owner(db: Session, owner_id: int) -> list[Job]:
    return list(db.scalars(select(Job).where(Job.owner_id == owner_id).order_by(Job.id.desc())))


def get_for_owner(db: Session, owner_id: int, job_id: int) -> Job | None:
    return db.scalar(select(Job).where(Job.id == job_id, Job.owner_id == owner_id))


def create(db: Session, owner_id: int, title: str, description: str) -> Job:
    job = Job(owner_id=owner_id, title=title, description=description)
    db.add(job)
    db.commit()
    return job


def update(db: Session, job: Job, title: str, description: str) -> Job:
    job.title = title
    job.description = description
    job.extraction = None  # editing the JD invalidates the cached extraction
    db.commit()
    return job


def delete(db: Session, job: Job) -> None:
    db.delete(job)
    db.commit()
