import pytest

from app.schemas.extraction import JobExtraction, SkillGroup
from app.schemas.ranking import Breakdown, RankedCandidate
from app.services.ranking import _requirements, job_profile, skill_key
from app.services.skills import canonical, expand_with_parents
from app.services.summary import facts_for, numbers_ok


def _jx(**kw: object) -> JobExtraction:
    base: dict[str, object] = dict(required_skills=[], preferred_skills=[], min_years_experience=2,
                                   education=[], titles=["Backend Engineer"])
    return JobExtraction(**{**base, **kw})  # type: ignore[arg-type]


def test_group_needs_one_alternative() -> None:
    jx = _jx(required_skills=["sql"], required_groups=[
        SkillGroup(any_of=["Java", "Python", "Go"]), SkillGroup(any_of=["AWS", "Azure"])])
    cov, matched, missing, flat = _requirements(jx, {skill_key("Python"), skill_key("SQL")})
    assert cov == pytest.approx(2 / 3)
    assert matched == ["sql", "python"] and flat == ["sql", "python"]
    assert missing == ["one of: aws, azure"]


def test_old_cached_extraction_still_validates() -> None:
    old = {"required_skills": ["python"], "preferred_skills": [], "min_years_experience": 1,
           "education": [], "titles": []}
    assert JobExtraction.model_validate(old).required_groups == []


def test_group_alternatives_feed_job_profile_and_version_control_alias() -> None:
    jx = _jx(required_groups=[SkillGroup(any_of=["Java", "Go"])])
    assert "java" in job_profile(jx) and "go" in job_profile(jx)
    assert canonical("Version Control Systems") == canonical("Git")


def test_digits_inside_skill_names_are_allowed() -> None:
    c = RankedCandidate(
        rank=1, resume_id=1, display_name="a", score=50,
        breakdown=Breakdown(semantic=0.5, skills=0.5, experience=0.5),
        matched_required=["python"], missing_required=["oauth 2.0"], matched_preferred=[],
        years_experience=3, explanation="", evidence=[])
    _, allowed = facts_for(c, _jx())
    assert numbers_ok("Missing OAuth 2.0 and has 3 years.", allowed)
    assert not numbers_ok("Has 12 years.", allowed)


def test_slash_joined_alternatives_are_split_and_deduped() -> None:
    jx = _jx(required_skills=["Java", "Python", "SQL"],
             required_groups=[SkillGroup(any_of=["Java / Spring Boot", "Python / Django / FastAPI", "Go"])])
    assert jx.required_groups[0].any_of == ["java", "spring boot", "python", "django", "fastapi", "go"]
    assert jx.required_skills == ["sql"]


def test_generic_concepts_dropped() -> None:
    jx = _jx(required_skills=["Data Structures", "Algorithms", "Object-Oriented Programming", "Git"],
             preferred_skills=["System Design", "Redis"])
    assert jx.required_skills == ["git"] and jx.preferred_skills == ["redis"]


def test_microservices_and_nosql_aliases() -> None:
    assert canonical("Microservices Architecture") == canonical("microservices")
    assert canonical("NoSQL databases") == canonical("NoSQL")


def test_child_technology_satisfies_parent_category() -> None:
    have = expand_with_parents({skill_key("PostgreSQL"), skill_key("AWS")})
    assert {skill_key("SQL"), skill_key("Cloud")} <= have
    assert skill_key("NoSQL") not in have
    jx = _jx(required_skills=["sql"], required_groups=[SkillGroup(any_of=["cloud", "aws", "azure"])])
    cov, _, missing, _ = _requirements(jx, have)
    assert cov == 1.0 and missing == []
