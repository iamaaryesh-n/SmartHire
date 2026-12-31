# SmartHire

Resume screening and ranking for recruiters. Paste a job description, upload PDF resumes, and get a ranked list with a per-candidate explanation, evidence lines from the resume, optional AI summaries, and a CSV export.

**Live demo:** https://smarthire-onweb.vercel.app (synthetic data only; registration is closed, and the first request can take about a minute while the free server wakes).

![Login](docs/login.png)
![Ranked results](docs/results.png)

## How it works

```mermaid
flowchart LR
  UI["React UI"] -->|"JWT, REST"| API["FastAPI"]
  API --> VAL["PDF validation + pdfplumber"]
  API --> RED["PII redaction"]
  RED --> RG["LangGraph resume graph"]
  RG --> LLM["LangChain provider interface (Gemini, Groq)"]
  API --> JG["LangGraph ranking graph"]
  JG --> EMB["MiniLM embeddings (ONNX) + exact vector search"]
  API --> DB[("SQLite / PostgreSQL")]
```

**Resume graph (LangGraph):** extract, then verify that every extracted skill appears in the resume text, then retry once if any do not, then finalize (skills still unsupported are dropped).

```mermaid
flowchart LR
  A[extract] --> B[verify]
  B -->|"unsupported skills, first attempt"| A
  B -->|otherwise| C[finalize]
```

**Ranking graph (LangGraph):** extract the job, extract the resumes, score, optionally write summaries. Generated diagrams of both graphs: [docs/graphs.md](docs/graphs.md).

**LangChain** provides the model interface: a prompt template piped into `with_structured_output(schema)`, behind a small provider interface (Gemini; a Groq adapter exists but was not evaluated). Tracing is disabled so resume text is never sent to a tracing service.

**Scoring (0-100):** 0.4 profile similarity (embedding of titles, skills and degrees, without institution names) + 0.4 requirement coverage + 0.2 experience fit. Requirement coverage counts alternatives ("Java / Python / Go") as one requirement, treats PostgreSQL as satisfying SQL and AWS as satisfying cloud, and normalizes aliases (JS = JavaScript). Years of experience are computed in code from the role dates the LLM extracts (overlaps counted once, gaps excluded). **The weights are my choice and have not been tuned or validated.**

## Features

- Schema-validated LLM extraction of resumes and job descriptions, cached and versioned
- Evidence lines per matched skill, a deterministic explanation, optional grounded LLM summaries (numbers in a summary are checked against the data)
- Search, sort, list and matrix views, and a candidate detail panel
- Select candidates and export a CSV that opens in Excel (formula-injection protected)
- Delete-my-data endpoint, per-user data isolation

## Deployment

| Part | Host |
|---|---|
| Frontend (React + Vite) | Vercel |
| Backend (Docker) | Render free web service, 512 MB |
| Database | Neon PostgreSQL |

The backend runs MiniLM through `fastembed` (ONNX) instead of PyTorch to fit in 512 MB. In a local Docker test with that limit it used about 311 MiB after a ranking. Uploaded PDF files are temporary on the free host; the extracted text is kept in the database.

## Security and privacy

- Argon2 password hashing, short-lived JWTs, login timing equalized for unknown emails
- Every query is scoped to the owner; cross-user access returns 404 (tested)
- Uploads: PDF magic bytes, size and page limits, random stored file names
- Prompt injection: fixed system prompts, untrusted text escaped and delimited, schema-validated output, no LLM tools, retry prompts never repeat model output
- Per-visitor and per-user rate limits, strict CORS, security headers, secrets only in environment variables, resume text never logged
- Registration can be switched off (`ALLOW_REGISTRATION=false`)
- Emails, phone numbers, profile URLs and the candidate's name are replaced with placeholders before text reaches the LLM (a name heuristic, not guaranteed to catch every name)
- `pip-audit` and `npm audit` run in CI. One documented exception: Pillow advisory GHSA-rr9w-vmjp-9cg9 had no fixed release when added. SmartHire's code never calls the affected `ImageMath` functions, and a test checks that PDF parsing does not load Pillow (`backend/tests/test_pillow_unused.py`).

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

Tests: `python -m pytest` from `backend` (101 tests). Docker: `docker compose up --build`, then open http://localhost:8080.

## Evaluation

Re-runnable from `backend`:
```
python ..\eval\scripts\generate_data.py                    # 30 easy templated resumes
python ..\eval\scripts\generate_hard.py --split heldout    # 36 hard resumes, never tuned against
python ..\eval\scripts\run_all.py                          # live LLM + embeddings; writes eval/results/report_<run>.md
python ..\eval\scripts\run_all.py --skip-run --run <saved run file>    # recompute a report without API calls
```
Results (2026-12-30, `gemini-3.5-flash-lite`), full reports in `eval/results/report_20261230T101224.md` (held-out) and `eval/results/report_20261230T102515.md` (easy set). These runs used `sentence-transformers` for embeddings, before the switch to `fastembed`; the metrics below measure extraction, which does not use embeddings.

| Metric | Result |
|---|---|
| Held-out set (36 synthetic resumes: two-column layouts, skill aliases, overlapping roles, employment gaps, current roles, missing skills sections): skill precision / recall / F1 | 0.992 / 1.000 / 0.996 |
| Held-out: years of experience within ±0.5 years | 36 of 36 (MAE 0.000 years) |
| Held-out: skill F1 without the alias map | 0.912 |
| Prompt-injection test resumes handled correctly (easy-set run) | 4 of 4 |
| Extraction failures after retries (held-out and easy runs) | 0 of 66 |

Name-swap check (2026-12-20, 15 held-out resumes, name and contact details changed across four name groups): the redacted text was identical for 15 of 15. Without redaction, extracted skills or years differed for 0 of 15 swapped pairs and 0 of 15 repeat-extraction controls. The sample is 15 resumes.

## Limitations

- All evaluation data is synthetic and generated from templates, so the scores show the pipeline works as designed, not accuracy on real resumes.
- Ranking quality has not been validated against human judgments, and the score weights are untuned.
- Job-description extraction has not been evaluated separately, and skill matching relies on a hand-written alias map, so unseen synonyms are compared as plain text.
- Scanned (image-only) PDFs are not supported; there is no OCR.
- SmartHire is decision support: a human makes every hiring decision, and real candidate data should not go through a free API key.