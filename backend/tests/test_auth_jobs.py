from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Job
from tests.conftest import auth_headers

JOB = {"title": "Backend Engineer", "description": "Python, FastAPI and SQL experience needed."}


def test_register_duplicate_and_login(client: TestClient) -> None:
    body = {"email": "a@example.com", "password": "password123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409
    assert client.post("/api/auth/login", json=body).status_code == 200
    bad = {"email": "a@example.com", "password": "wrongpass1"}
    assert client.post("/api/auth/login", json=bad).status_code == 401


def test_weak_password_rejected(client: TestClient) -> None:
    r = client.post("/api/auth/register", json={"email": "a@example.com", "password": "short"})
    assert r.status_code == 422


def test_jobs_require_auth(client: TestClient) -> None:
    assert client.get("/api/jobs").status_code == 401
    bad = {"Authorization": "Bearer garbage"}
    assert client.get("/api/jobs", headers=bad).status_code == 401


def test_job_crud(client: TestClient) -> None:
    h = auth_headers(client, "a@example.com")
    job = client.post("/api/jobs", json=JOB, headers=h).json()
    assert client.get(f"/api/jobs/{job['id']}", headers=h).json()["title"] == JOB["title"]
    upd = {**JOB, "title": "Senior Engineer"}
    assert client.put(f"/api/jobs/{job['id']}", json=upd, headers=h).json()["title"] == "Senior Engineer"
    assert len(client.get("/api/jobs", headers=h).json()) == 1
    assert client.delete(f"/api/jobs/{job['id']}", headers=h).status_code == 204
    assert client.get(f"/api/jobs/{job['id']}", headers=h).status_code == 404


def test_user_isolation(client: TestClient) -> None:
    ha = auth_headers(client, "a@example.com")
    hb = auth_headers(client, "b@example.com")
    job_id = client.post("/api/jobs", json=JOB, headers=ha).json()["id"]
    assert client.get("/api/jobs", headers=hb).json() == []
    assert client.get(f"/api/jobs/{job_id}", headers=hb).status_code == 404
    assert client.put(f"/api/jobs/{job_id}", json=JOB, headers=hb).status_code == 404
    assert client.delete(f"/api/jobs/{job_id}", headers=hb).status_code == 404
    assert client.get(f"/api/jobs/{job_id}", headers=ha).status_code == 200


def test_delete_my_data(client: TestClient, db_session: Session) -> None:
    h = auth_headers(client, "a@example.com")
    client.post("/api/jobs", json=JOB, headers=h)
    assert client.delete("/api/auth/me", headers=h).status_code == 204
    assert db_session.scalar(select(func.count()).select_from(Job)) == 0
    assert client.get("/api/auth/me", headers=h).status_code == 401
