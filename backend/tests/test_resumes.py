from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import auth_headers
from tests.pdf_factory import make_pdf

JOB = {"title": "Backend Engineer", "description": "Python, FastAPI and SQL experience needed."}


def _job(client: TestClient, h: dict[str, str]) -> int:
    return int(client.post("/api/jobs", json=JOB, headers=h).json()["id"])


def _upload(client: TestClient, h: dict[str, str], job_id: int, data: bytes, name: str = "cv.pdf"):
    return client.post(
        f"/api/jobs/{job_id}/resumes", files={"file": (name, data, "application/pdf")}, headers=h
    )


def test_upload_extracts_text_and_randomizes_name(client: TestClient, upload_dir: Path) -> None:
    h = auth_headers(client, "a@example.com")
    jid = _job(client, h)
    r = _upload(client, h, jid, make_pdf(), "../../evil name.pdf")
    assert r.status_code == 201
    body = r.json()
    assert body["display_name"] == "evil name.pdf"
    assert body["page_count"] == 1
    detail = client.get(f"/api/jobs/{jid}/resumes/{body['id']}", headers=h).json()
    assert "FastAPI" in detail["text"]
    files = list(upload_dir.iterdir())
    assert len(files) == 1 and files[0].suffix == ".pdf" and "evil" not in files[0].name


def test_rejects_non_pdf_and_corrupt(client: TestClient) -> None:
    h = auth_headers(client, "a@example.com")
    jid = _job(client, h)
    assert _upload(client, h, jid, b"hello world " * 20).status_code == 415
    assert _upload(client, h, jid, b"%PDF-1.4 garbage" * 5).status_code == 422


def test_size_and_page_limits(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    h = auth_headers(client, "a@example.com")
    jid = _job(client, h)
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 500)
    assert _upload(client, h, jid, make_pdf()).status_code == 413
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 5_000_000)
    monkeypatch.setattr(get_settings(), "max_pdf_pages", 2)
    assert _upload(client, h, jid, make_pdf(pages=3)).status_code == 422


def test_no_text_pdf_rejected(client: TestClient) -> None:
    h = auth_headers(client, "a@example.com")
    assert _upload(client, h, _job(client, h), make_pdf(text="x")).status_code == 422


def test_resume_isolation(client: TestClient) -> None:
    ha = auth_headers(client, "a@example.com")
    hb = auth_headers(client, "b@example.com")
    ja = _job(client, ha)
    jb = _job(client, hb)
    rid = _upload(client, ha, ja, make_pdf()).json()["id"]
    assert _upload(client, hb, ja, make_pdf()).status_code == 404
    assert client.get(f"/api/jobs/{ja}/resumes", headers=hb).status_code == 404
    assert client.get(f"/api/jobs/{ja}/resumes/{rid}", headers=hb).status_code == 404
    assert client.get(f"/api/jobs/{jb}/resumes/{rid}", headers=hb).status_code == 404
    assert client.delete(f"/api/jobs/{ja}/resumes/{rid}", headers=hb).status_code == 404


def test_files_removed_on_delete(client: TestClient, upload_dir: Path) -> None:
    h = auth_headers(client, "a@example.com")
    jid = _job(client, h)
    rid = _upload(client, h, jid, make_pdf()).json()["id"]
    assert client.delete(f"/api/jobs/{jid}/resumes/{rid}", headers=h).status_code == 204
    assert list(upload_dir.iterdir()) == []
    _upload(client, h, jid, make_pdf())
    assert client.delete(f"/api/jobs/{jid}", headers=h).status_code == 204
    assert list(upload_dir.iterdir()) == []
    jid2 = _job(client, h)
    _upload(client, h, jid2, make_pdf())
    assert client.delete("/api/auth/me", headers=h).status_code == 204
    assert list(upload_dir.iterdir()) == []
