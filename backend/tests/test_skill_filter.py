from app.schemas.extraction import ResumeExtraction


def test_title_like_skills_dropped() -> None:
    x = ResumeExtraction(
        skills=["Python", "ML Engineer", "Site Reliability Engineer", "engineer", "Data Engineering", "Kubernetes"],
        years_experience=1, education=[], titles=[],
    )
    assert x.skills == ["python", "data engineering", "kubernetes"]
