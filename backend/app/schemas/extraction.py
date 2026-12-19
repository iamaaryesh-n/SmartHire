from pydantic import BaseModel, Field, field_validator


def _norm(items: list[str], lower: bool, limit: int) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        s = " ".join(str(it).split())[:120]
        key = s.lower()
        if s and key not in seen:
            seen.add(key)
            out.append(key if lower else s)
    return out[:limit]


def _years(v: float) -> float:
    if not 0 <= v <= 60:
        raise ValueError("years out of range")
    return round(float(v), 1)


class ResumeExtraction(BaseModel):
    skills: list[str] = Field(description="Skills explicitly stated in the resume")
    years_experience: float = Field(description="Total professional work experience in years")
    education: list[str] = Field(description='One entry per degree: "Degree, Field, Institution"')
    titles: list[str] = Field(description="Job titles held")

    @field_validator("skills")
    @classmethod
    def _skills(cls, v: list[str]) -> list[str]:
        return _norm(v, True, 60)

    @field_validator("education", "titles")
    @classmethod
    def _others(cls, v: list[str]) -> list[str]:
        return _norm(v, False, 20)

    @field_validator("years_experience")
    @classmethod
    def _yrs(cls, v: float) -> float:
        return _years(v)


class JobExtraction(BaseModel):
    required_skills: list[str] = Field(description="Skills the posting explicitly requires")
    preferred_skills: list[str] = Field(description="Nice-to-have skills")
    min_years_experience: float = Field(description="Minimum years required, 0 if unstated")
    education: list[str] = Field(description="Required degrees")
    titles: list[str] = Field(description="The job title and close variants")

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def _skills(cls, v: list[str]) -> list[str]:
        return _norm(v, True, 60)

    @field_validator("education", "titles")
    @classmethod
    def _others(cls, v: list[str]) -> list[str]:
        return _norm(v, False, 20)

    @field_validator("min_years_experience")
    @classmethod
    def _yrs(cls, v: float) -> float:
        return _years(v)
