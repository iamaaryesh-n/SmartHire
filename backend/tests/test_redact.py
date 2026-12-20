import sys
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.extraction import ResumeExtraction
from app.services.extraction import extract_resume
from app.services.ranking import resume_profile
from app.services.redact import redact
from tests.conftest import auth_headers
from tests.fakes import FakeEmbedder, FakeLLM
from tests.pdf_factory import make_pdf
from tests.test_extraction_service import _resume
from tests.test_ranking import JOB, JOB_X, RES_A, _use

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval" / "scripts"))
import fairness as f  # noqa: E402


def test_contact_details_and_name_removed() -> None:
    t = ("Asha Verma\nEmail: asha.verma@example.com | Phone: +91 98765 43210\n"
         "linkedin.com/in/asha-verma https://github.com/asha\nPython developer")
    out = redact(t)
    assert "asha" not in out.lower() and "98765" not in out
    assert all(x in out for x in ("[EMAIL]", "[PHONE]", "[URL]", "[CANDIDATE]", "Python developer"))


def test_dates_untouched() -> None:
    t = "Asha Verma\nMar 2020 - Present\n2019-2021\n03/2021 - 08/2022\n2018 2019 2020\n98765 43210 call"
    out = redact(t)
    for keep in ("Mar 2020 - Present", "2019-2021", "03/2021 - 08/2022", "2018 2019 2020"):
        assert keep in out
    assert "[PHONE]" in out


def test_title_and_skill_lines_not_names() -> None:
    assert redact("Backend Engineer\nPython") == "Backend Engineer\nPython"
    assert redact("Machine Learning\nAsha Verma\nBuilt ML models").startswith("Machine Learning\n[CANDIDATE]")
    assert "Curriculum" in redact("Curriculum Vitae\nAsha Verma\nx")


def test_name_removed_everywhere_and_merged_column_line() -> None:
    out = redact("Priya Rao\nPriya worked at Acme. Rao led the team.")
    assert "Priya" not in out and "Rao" not in out
    out = redact("SKILLS Priya Rao (synthetic sample)\nEDUCATION\nB.Tech")
    assert "Priya" not in out and "SKILLS" in out and "EDUCATION" in out


def test_skill_word_name_token_kept() -> None:
    out = redact("Java Smith\nBuilt services with Java")
    assert "Smith" not in out and out.endswith("with Java")


def test_llm_never_sees_pii_but_db_keeps_it(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    r = _resume(db_session)
    r.text = "Asha Verma\nEmail: asha@example.com\nPython developer"
    db_session.commit()
    ok = ResumeExtraction(skills=[], years_experience=0, education=[], titles=[])
    fake = FakeLLM([ok])
    extract_resume(db_session, fake, r)
    assert "Asha" not in fake.last_input and "asha@" not in fake.last_input
    assert "Python developer" in fake.last_input and "Asha Verma" in r.text
    r.extraction = None
    monkeypatch.setattr(get_settings(), "redact_pii", False)
    fake2 = FakeLLM([ok])
    extract_resume(db_session, fake2, r)
    assert "Asha" in fake2.last_input


def test_score_ignores_names_and_filenames(client) -> None:  # type: ignore[no-untyped-def]
    h = auth_headers(client, "a@example.com")
    jid = client.post("/api/jobs", json=JOB, headers=h).json()["id"]
    for name, who in (("alice_smith.pdf", "Alice Smith"), ("rahul_verma.pdf", "Rahul Verma")):
        text = f"{who} is a Python developer with five years of experience building FastAPI services and Docker"
        files = {"file": (name, make_pdf(text=text), "application/pdf")}
        client.post(f"/api/jobs/{jid}/resumes", files=files, headers=h)
    _use(FakeLLM([JOB_X, RES_A, RES_A]), FakeEmbedder())
    scores = [c["score"] for c in client.post(f"/api/jobs/{jid}/rank", headers=h).json()["ranked"]]
    assert len(scores) == 2 and scores[0] == scores[1]


def test_institution_not_in_embedding_profile() -> None:
    x = ResumeExtraction(skills=["python"], years_experience=1, titles=["Dev"],
                         education=["B.Tech, Computer Science, Example Institute of Technology"])
    p = resume_profile(x)
    assert "Example" not in p and "Computer Science" in p


def test_name_and_contact_swap_identical_after_redaction() -> None:
    text = ("Priya Rao (synthetic sample)\nFrontend Developer\nEXPERIENCE\n"
            "UI Engineer, Zeta Analytics, 04/2024 - 09/2025\n- Built web interfaces using CSS and React.\n")
    a, b, _ = f.build_variants(text, 3) or ("", "", "")
    assert "Priya" in a and "Priya" not in b and a != b
    assert redact(a) == redact(b) and "04/2024 - 09/2025" in redact(a)
