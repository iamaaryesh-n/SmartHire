import csv
import io

from fastapi.testclient import TestClient

from app.services.export import HEADER, export_filename, safe_cell
from app.services.redact import contact_info
from tests.conftest import auth_headers
from tests.fakes import FakeEmbedder, FakeLLM
from tests.test_ranking import JOB_X, RES_A, RES_B, _setup, _use


def _rows(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))


def test_formula_injection_neutralized() -> None:
    assert safe_cell('=HYPERLINK("http://x","click")').startswith("'=")
    for bad in ("+1+1", "-2+3", "@SUM(A1)", "\tcmd", "\rx"):
        assert safe_cell(bad).startswith("'")
    assert safe_cell("Priya Rao") == "Priya Rao" and safe_cell(None) == ""


def test_filename_is_slugged() -> None:
    from datetime import date

    assert export_filename('Backend/Engineer "2"', date(2026, 12, 25)) == "smarthire_backend-engineer-2_2026-12-25.csv"
    assert export_filename("???", date(2026, 12, 25)) == "smarthire_job_2026-12-25.csv"


def test_contact_info() -> None:
    t = "Asha Verma\nEmail: asha.verma@example.com | Phone: +91 98765 43210\nPython developer"
    assert contact_info(t) == ("Asha Verma", "asha.verma@example.com", "+91 98765 43210")
    assert contact_info("Backend Engineer\nPython") == (None, None, None)


def test_export_endpoint_all_subset_and_isolation(client: TestClient) -> None:
    h, jid = _setup(client)
    _use(FakeLLM([JOB_X, RES_A, RES_B]), FakeEmbedder())
    r = client.post(f"/api/jobs/{jid}/export", json={}, headers=h)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"] and r.text.startswith("\ufeff")
    rows = _rows(r.text)
    assert rows[0] == HEADER and [x[4] for x in rows[1:]] == ["a.pdf", "b.pdf"] and rows[1][0] == "1"

    ids = {x["display_name"]: x["id"] for x in client.get(f"/api/jobs/{jid}/resumes", headers=h).json()}
    sub = _rows(client.post(f"/api/jobs/{jid}/export", json={"resume_ids": [ids["b.pdf"]]}, headers=h).text)
    assert len(sub) == 2 and sub[1][4] == "b.pdf" and sub[1][0] == "2"  # keeps its place in the full ranking

    hb = auth_headers(client, "b@example.com")
    assert client.post(f"/api/jobs/{jid}/export", json={}, headers=hb).status_code == 404
    assert client.post(f"/api/jobs/{jid}/export", json={}).status_code == 401
