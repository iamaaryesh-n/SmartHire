import re

from pydantic import BaseModel, Field, field_validator, model_validator

from app.services.skills import canonical

_SPLIT = re.compile(r"\s*(?:/|\||\bor\b)\s*", re.I)
_GENERIC = {"datastructures", "algorithms", "objectorientedprogramming", "oop", "systemdesign",
            "distributedsystems", "designpatterns", "problemsolving", "communication", "teamwork",
            "datastructuresandalgorithms"}


def _not_generic(s: str) -> bool:
    return re.sub(r"[^a-z]", "", s.lower()) not in _GENERIC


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


class Role(BaseModel):
    start: str = Field(description="Role start as YYYY-MM")
    end: str = Field(description="Role end as YYYY-MM, or 'present' if the role is current")

    @field_validator("start", "end")
    @classmethod
    def _trim(cls, v: str) -> str:
        return v.strip()[:20]


_TITLE_TAILS = {"engineer", "developer", "architect", "analyst", "scientist", "manager",
                "administrator", "consultant", "intern"}


def _not_title(s: str) -> bool:
    return s.split()[-1] not in _TITLE_TAILS if s.split() else False


class ResumeExtraction(BaseModel):
    skills: list[str] = Field(description="Skills explicitly stated in the resume")
    years_experience: float = Field(description="Total professional work experience in years")
    education: list[str] = Field(description='One entry per degree: "Degree, Field, Institution"')
    titles: list[str] = Field(description="Job titles held")
    roles: list[Role] = Field(
        default_factory=list, description="Every dated job, newest or oldest first, overlaps included"
    )

    @field_validator("skills")
    @classmethod
    def _skills(cls, v: list[str]) -> list[str]:
        return [s for s in _norm(v, True, 60) if _not_title(s)]

    @field_validator("education", "titles")
    @classmethod
    def _others(cls, v: list[str]) -> list[str]:
        return _norm(v, False, 20)

    @field_validator("years_experience")
    @classmethod
    def _yrs(cls, v: float) -> float:
        return _years(v)

    @field_validator("roles")
    @classmethod
    def _roles(cls, v: list[Role]) -> list[Role]:
        return v[:30]


class SkillGroup(BaseModel):
    any_of: list[str] = Field(description="Alternatives; the candidate needs at least one of them")

    @field_validator("any_of")
    @classmethod
    def _alts(cls, v: list[str]) -> list[str]:
        parts = [p for item in v for p in _SPLIT.split(item) if p.strip()]
        return _norm(parts, True, 15)


class JobExtraction(BaseModel):
    required_skills: list[str] = Field(description="Skills the posting explicitly requires")
    preferred_skills: list[str] = Field(description="Nice-to-have skills")
    min_years_experience: float = Field(description="Minimum years required, 0 if unstated")
    education: list[str] = Field(description="Required degrees")
    titles: list[str] = Field(description="The job title and close variants")
    required_groups: list[SkillGroup] = Field(
        default_factory=list,
        description="Requirements the posting satisfies with any one of several alternatives",
    )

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

    @field_validator("required_groups")
    @classmethod
    def _groups(cls, v: list[SkillGroup]) -> list[SkillGroup]:
        return [g for g in v[:10] if g.any_of]

    @model_validator(mode="after")
    def _clean(self) -> "JobExtraction":
        grouped = {canonical(a) for g in self.required_groups for a in g.any_of}
        self.required_skills = [s for s in self.required_skills
                                if canonical(s) not in grouped and _not_generic(s)]
        self.preferred_skills = [s for s in self.preferred_skills if _not_generic(s)]
        return self
