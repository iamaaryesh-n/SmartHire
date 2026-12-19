from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    display_name: str
    page_count: int
    created_at: datetime


class ResumeDetail(ResumeOut):
    text: str
    extraction: dict[str, Any] | None = None
