from pydantic import BaseModel


class Evidence(BaseModel):
    skill: str
    snippet: str


class Breakdown(BaseModel):
    semantic: float
    skills: float
    experience: float


class RequirementOut(BaseModel):
    label: str
    options: list[str]


class RankedCandidate(BaseModel):
    rank: int
    resume_id: int
    display_name: str
    score: float
    breakdown: Breakdown
    matched_required: list[str]
    missing_required: list[str]
    matched_preferred: list[str]
    years_experience: float
    explanation: str
    evidence: list[Evidence]
    summary: str | None = None
    candidate_name: str | None = None
    email: str | None = None
    phone: str | None = None
    requirements_met: list[bool] = []


class FailedResume(BaseModel):
    resume_id: int
    display_name: str


class RankingOut(BaseModel):
    ranked: list[RankedCandidate]
    failed: list[FailedResume]
    requirements: list[RequirementOut] = []
