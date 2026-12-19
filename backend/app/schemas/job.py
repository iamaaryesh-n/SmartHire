from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class JobIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=10, max_length=20000)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    extraction: dict[str, Any] | None = None
    created_at: datetime
