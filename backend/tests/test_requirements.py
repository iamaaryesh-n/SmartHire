from fastapi.testclient import TestClient

from app.schemas.extraction import JobExtraction, SkillGroup
from app.services.ranking import _requirements, requirement_defs, requirement_hits, skill_key
from tests.fakes import FakeEmbedder, FakeLLM
from tests.test_ranking import JOB_X, RES_A, RES_B, _setup, _use


def test_hits_align_with_requirements_function() -> None:
    jx = JobExtraction(required_skills=["sql", "git", "SQL"], preferred_skills=[], min_years_experience=1,
                       education=[], titles=["Dev"],
                       required_groups=[SkillGroup(any_of=["Java", "Python", "Go", "Rust"])])
    defs = requirement_defs(jx)
    assert [d[0] for d in defs] == ["sql", "git", "java / python / go +1"]
    have = {skill_key("Python"), skill_key("SQL")}
    hits = requirement_hits(defs, have)
    assert hits == [True, False, True]
    _, matched, missing, _ = _requirements(jx, have)
    assert hits.count(True) == len(matched) and hits.count(False) == len(missing)


def test_rank_response_includes_requirements(client: TestClient) -> None:
    h, jid = _setup(client)
    _use(FakeLLM([JOB_X, RES_A, RES_B]), FakeEmbedder())
    body = client.post(f"/api/jobs/{jid}/rank", headers=h).json()
    assert [r["label"] for r in body["requirements"]] == ["python", "fastapi", "sql"]
    assert [c["requirements_met"] for c in body["ranked"]] == [[True, True, False], [False, False, False]]
