import pytest
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.extraction import extract_resume
from app.services.ranking import _coverage, evidence_snippets, skill_key
from app.services.skills import canonical, plain_key, surface_forms
from tests.fakes import FakeLLM
from tests.test_extraction_service import GOOD, _resume


def test_aliases_collapse() -> None:
    assert canonical("JS") == canonical("JavaScript") == "javascript"
    assert canonical("Node") == canonical("Node.js") == canonical("NodeJS") == "nodejs"
    assert canonical("Postgres") == canonical("PostgreSQL") == "postgresql"
    assert canonical("K8s") == canonical("Kubernetes")
    assert canonical("Amazon Web Services") == canonical("AWS")
    assert canonical("Natural Language Processing") == canonical("NLP")
    assert canonical("RESTful APIs") == canonical("REST") == canonical("REST APIs")


def test_distinct_skills_not_merged() -> None:
    assert canonical("Java") != canonical("JavaScript")
    assert len({canonical(x) for x in ["C", "C++", "C#"]}) == 3
    assert canonical("Spring") != canonical("Spring Boot")
    assert canonical("React") != canonical("React Native")


def test_unknown_skill_falls_back_to_plain_key() -> None:
    assert canonical("Some-Tool 2") == plain_key("Some-Tool 2") == "sometool2"


def test_surface_forms_and_alias_evidence() -> None:
    assert {"javascript", "js", "es6"} <= {f.lower() for f in surface_forms("javascript")}
    ev = evidence_snippets("Built dashboards in JS and CSS\nUsed Postgres daily", ["javascript", "postgresql"])
    assert [e.skill for e in ev] == ["javascript", "postgresql"] and "JS" in ev[0].snippet


def test_coverage_uses_aliases_and_dedupes() -> None:
    cov, matched, missing = _coverage(["javascript", "sql"], {skill_key("JS")})
    assert (cov, matched, missing) == (0.5, ["javascript"], ["sql"])
    assert _coverage(["JS", "JavaScript"], {"javascript"}) == (1.0, ["JS"], [])


def test_system_prompt_contains_pinned_date(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "reference_date", "2025-12-31")
    fake = FakeLLM([GOOD])
    extract_resume(db_session, fake, _resume(db_session))
    assert "2025-12-31" in fake.last_system
