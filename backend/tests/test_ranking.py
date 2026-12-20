import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_embed, get_llm
from app.core.config import get_settings
from app.main import app
from app.schemas.extraction import JobExtraction, ResumeExtraction
from app.services.llm import LLMError
from app.services.ranking import experience_fit, skill_key
from tests.conftest import auth_headers
from tests.fakes import FakeEmbedder, FakeLLM
from tests.pdf_factory import make_pdf

JOB = {"title": "Backend Engineer", "description": "Python, FastAPI and SQL experience needed."}
TEXT_A = "Jane Doe Python developer with five years of experience building FastAPI services and Docker"
TEXT_B = "John Roe Java developer with ten years of experience building Spring services"
JOB_X = JobExtraction(required_skills=["python", "fastapi", "sql"], preferred_skills=["docker"],
                      min_years_experience=3, education=[], titles=["Backend Engineer"])
RES_A = ResumeExtraction(skills=["python", "fastapi", "docker"], years_experience=5,
                         education=[], titles=["Backend Engineer"])
RES_B = ResumeExtraction(skills=["java", "spring"], years_experience=1,
                         education=[], titles=["Java Developer"])


def _setup(client: TestClient) -> tuple[dict[str, str], int]:
    h = auth_headers(client, "a@example.com")
    jid = client.post("/api/jobs", json=JOB, headers=h).json()["id"]
    for name, text in (("a.pdf", TEXT_A), ("b.pdf", TEXT_B)):
        files = {"file": (name, make_pdf(text=text), "application/pdf")}
        client.post(f"/api/jobs/{jid}/resumes", files=files, headers=h)
    return h, jid


def _use(llm: FakeLLM, emb: FakeEmbedder) -> None:
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[get_embed] = lambda: emb


def test_unit_helpers() -> None:
    assert skill_key("Node.js") == skill_key("nodejs") == "nodejs"
    assert skill_key("C++") == "c++"
    assert experience_fit(5, 3) == 1.0 and experience_fit(1, 4) == 0.25
    assert experience_fit(0, 0) == 1.0


def test_ranking_scores_evidence_and_caching(client: TestClient) -> None:
    h, jid = _setup(client)
    llm, emb = FakeLLM([JOB_X, RES_A, RES_B]), FakeEmbedder()
    _use(llm, emb)
    body = client.post(f"/api/jobs/{jid}/rank", headers=h).json()
    a, b = body["ranked"]
    assert (a["rank"], a["display_name"], b["rank"]) == (1, "a.pdf", 2)
    assert a["score"] > b["score"]
    assert a["matched_required"] == ["python", "fastapi"] and a["missing_required"] == ["sql"]
    assert a["matched_preferred"] == ["docker"]
    assert a["breakdown"]["skills"] == pytest.approx(0.733, abs=1e-3)
    assert a["breakdown"]["experience"] == 1.0
    assert "Missing: sql" in a["explanation"]
    ev = {e["skill"]: e["snippet"] for e in a["evidence"]}
    assert "FastAPI" in ev["fastapi"]
    client.post(f"/api/jobs/{jid}/rank", headers=h)
    assert llm.calls == 3 and emb.calls == 3  # resume extractions and embeddings are cached


def test_failed_resume_reported_not_fatal(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "llm_retry_backoff", 0.0)
    h, jid = _setup(client)
    _use(FakeLLM([JOB_X, RES_A] + [LLMError("x")] * 3), FakeEmbedder())
    body = client.post(f"/api/jobs/{jid}/rank", headers=h).json()
    assert len(body["ranked"]) == 1 and body["failed"][0]["display_name"] == "b.pdf"


def test_rank_isolation(client: TestClient) -> None:
    _, jid = _setup(client)
    hb = auth_headers(client, "b@example.com")
    llm = FakeLLM([JOB_X])
    _use(llm, FakeEmbedder())
    assert client.post(f"/api/jobs/{jid}/rank", headers=hb).status_code == 404
    assert llm.calls == 0
