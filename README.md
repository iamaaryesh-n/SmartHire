# SmartHire

Resume screening and ranking. A recruiter pastes a job description, uploads PDF resumes, and gets a ranked list
with a per-candidate explanation and evidence lines from the resume.

## How it works

```mermaid
flowchart LR
  UI[React + Vite UI] -->|JWT, REST| API[FastAPI]
  API --> PDF[PDF validation + pdfplumber]
  API --> LLM[LLM provider interface<br/>Gemini via LangChain, Groq swappable]
  API --> EMB[all-MiniLM-L6-v2 embeddings]
  EMB --> FAISS[FAISS index, built per job]
  API --> DB[(SQLite / PostgreSQL<br/>SQLAlchemy + Alembic)]
  LLM -->|schema-validated JSON| API
```

1. **Extraction:** the LLM turns each resume and the JD into validated JSON (skills, years of experience, education, titles). Results are cached in the DB.
2. **Hybrid score (0-100):** weighted sum of embedding similarity (0.4), skill overlap with required and preferred skills (0.4), and experience fit (0.2).
3. **Explanation:** built deterministically from the extraction (matched and missing skills, years), plus the resume line that mentions each matched skill. No second LLM call, so nothing can be invented.

## Security

- Argon2 password hashing, 30-minute JWTs, login timing equalized for unknown emails.
- Every query is scoped by owner; cross-user access returns 404. Covered by tests.
- Uploads: PDF magic bytes, size and page limits, random stored filenames. "Delete my data" removes the account, rows and files.
- Prompt injection: fixed system prompt, untrusted text escaped and delimited, schema-validated output, no LLM tools.
- Rate limits per IP (auth) and per user (uploads, LLM calls), strict CORS, security headers, request size cap, secrets only in env vars, no resume text in logs.
- CI runs `pip-audit` and `npm audit`.

## Run locally (Windows)

```
cd backend
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy ..\.env.example ..\.env
python -c "import secrets;print('JWT_SECRET='+secrets.token_urlsafe(48))" >> ..\.env
```
Add `GEMINI_API_KEY` (free key from aistudio.google.com) to `.env`, then:
```
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```
In a second terminal: `cd frontend && npm install && npm run dev`, then open http://localhost:5173.
Tests: `python -m pytest` from `backend`. Docker: `docker compose up --build` (CI builds both images).

## Evaluation

Re-runnable from `backend`:
```
python ..\eval\scripts\generate_data.py          # 30 easy templated resumes (development set)
python ..\eval\scripts\generate_hard.py          # 24 hard resumes (development set)
python ..\eval\scripts\generate_hard.py --split heldout   # 36 hard resumes, different seed, never tuned against
python ..\eval\scripts\run_all.py                # live LLM + embeddings, writes eval/results/report.md
```
Held-out results (run 2026-12-20, `gemini-3.5-flash-lite`, `all-MiniLM-L6-v2`; resumes mix two-column layouts, skill aliases, overlapping roles, employment gaps, current roles and missing skills sections):

| Metric (36 held-out synthetic resumes) | Result |
|---|---|
| Skill extraction precision / recall / F1 | 0.988 / 1.000 / 0.994 |
| Years of experience within ±0.5 years | 36 of 36 (MAE 0.000 years) |
| Skill F1 without the alias map | 0.910 |
| Prompt-injection resumes handled correctly | 4 of 4 |
| Extractions failed after retries (Gemini API error) | 0 of 118 in the latest run; 2 of 90 in the previous run |

A separate set of 28 free-form resumes, rewritten by the same Gemini model and kept only when a code check confirmed the skills and dates survived, scored 0.998 skill F1 and 28 of 28 on experience. Treat that as a sanity check, not accuracy evidence: the writer and extractor are the same model, and the filter favors easy rewrites.

Years of experience are computed in code from the role dates the LLM extracts (overlaps counted once, gaps excluded), not estimated by the LLM. Full detail, including every error: `eval/results/report.md`.

### Limitations

- The resumes are synthetic and templated, so these scores are an easy-case upper bound, not a real-world accuracy figure.
- Ranking quality against human judgment has not been measured: no manual grades were collected. `eval/data/labels/manual_grades.csv` is ready for them.
- Single run. The Gemini model ignores the temperature setting, so repeat runs can differ slightly.
- Injection testing covers 4 payloads, which is a smoke test, not a security proof.
- All four synthetic sets score 0.99 skill F1 or higher, so they can no longer distinguish versions of the pipeline. None of this measures accuracy on resumes written by real people.
- Only month-precision dates are tested; year-only dates such as "2019-2021" are untested.
- Extraction failed on 2 of 90 resumes due to API errors; the cause was not recorded.