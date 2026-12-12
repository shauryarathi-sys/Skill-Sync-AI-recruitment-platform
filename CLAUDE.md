# AI-Powered Recruitment Platform — Project Documentation

## Project Overview

**Working Name:** MatchHire AI (frontend branding; backend app name in config)

**Problem:** Recruiters manually screening hundreds of resumes against job descriptions is slow and inconsistent. Keyword-based filters miss qualified candidates who phrase things differently and over-select unqualified ones who use the right buzzwords. Candidates have no visibility into how well they match a role before applying.

**Solution:** A recruitment platform with semantic matching — sentence embeddings understand meaning, not just keyword overlap. Candidates upload PDF resumes; the system extracts skills via spaCy and scores each application against the job description semantically.

---

## Core Features (Tier 1 — MVP) — Status

| # | Feature | Status |
|---|---------|--------|
| 1 | Auth + RBAC (JWT, candidate/recruiter/admin) | ✅ Implemented (`app/core/security.py`, `app/api/v1/auth.py`) |
| 2 | Job postings CRUD (recruiter-owned) | ✅ Implemented (`app/api/v1/jobs.py`) |
| 3 | Candidate applications (browse + apply with PDF) | ✅ Implemented (`app/api/v1/applications.py`) |
| 4 | Resume upload + parsing (PyMuPDF + spaCy) | ✅ Implemented (`app/services/resume_parser.py`) |
| 5 | Semantic match scoring (sentence-transformers) | ✅ Implemented (`app/services/match_scorer.py`) |
| 6 | Recruiter dashboard — ranked applicants per job | ✅ Implemented (`GET /jobs/{id}/applications` + `JobApplicants.jsx`) |
| 7 | Basic admin view (users/jobs/stats) | ✅ Implemented (`app/api/v1/admin.py`) |
| 8 | Deployed + GitHub README | ⚠️ Docker Compose ready; push to GitHub + deploy |

---

## Tier 2 — Stretch (Only After Tier 1 Verified End-to-End)

- Candidate-facing match score + missing skills view (partially: skill gap text shown to recruiter; candidate-facing view is Tier 2)
- Real-time notifications (call letters, status updates) — **not started, by design**
- Visual skill-gap breakdown UI — **not started, by design**
- Polish: animations, filters/search (basic search exists)

**Rule:** Build Tier 1 completely, end-to-end, before any Tier 2 work. No scope creep.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI (Python 3.12) |
| Database | PostgreSQL 16 (async via SQLAlchemy 2.0 + asyncpg) |
| Auth | JWT (python-jose) + bcrypt (passlib), RBAC dependencies |
| NLP - PDF | PyMuPDF (fitz) |
| NLP - Skills | spaCy (`en_core_web_sm` in Docker image; `lg` preferred locally — see `get_nlp()` fallback) |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`, 384-dim) |
| Frontend | React 18 + Vite 6, react-router-dom, axios |
| Deployment | Docker Compose (postgres + backend + frontend) |

---

## Database Schema (PostgreSQL)

- **users** — id (UUID), email (unique), password_hash, role enum (candidate/recruiter/admin), full_name, timestamps
- **jobs** — id, recruiter_id FK, title, description, required_skills (JSON list), status enum (open/closed/draft), timestamps
- **applications** — id, job_id FK, candidate_id FK, resume_file_path, resume_text, extracted_skills (JSON), match_score (float, indexed for ranking), skill_gap (JSON), status enum (pending/reviewed/shortlisted/rejected/hired), timestamps. Unique constraint on (job_id, candidate_id) — one application per candidate per job.

Managed via Alembic (`backend/alembic/`) or auto-created on startup (`init_db()`).

---

## API Design (prefix `/api/v1`)

```
POST   /auth/register            # Register
POST   /auth/login               # Login → access + refresh tokens
POST   /auth/refresh             # Refresh tokens
GET    /auth/me                  # Current user

POST   /jobs/                    # Create job (recruiter)
GET    /jobs/                    # List jobs (?status=open&search=…)
GET    /jobs/{id}                # Job detail
PATCH  /jobs/{id}                # Update job (owner/admin)
DELETE /jobs/{id}                # Delete job (owner/admin)
GET    /jobs/{id}/applications   # Ranked applicants (recruiter/owner, by match_score DESC)

POST   /applications/            # Apply with PDF upload (candidate) → parse + score
GET    /applications/me          # My applications (candidate)
GET    /applications/{id}        # Detail (candidate-owner / recruiter-owner / admin)
PATCH  /applications/{id}/status # Update status (recruiter-owner)

GET    /admin/users | /admin/jobs | /admin/stats   # Admin only
GET    /health                   # Health check
```

On apply: file validated (PDF only, ≤10MB) → saved to `UPLOAD_DIR` → text extracted → skills extracted → application row created → semantic score + skill gap computed → stored. (Runs inline for MVP; move to a background worker for large scale.)

---

## AI/NLP Pipeline

1. **Text extraction** — PyMuPDF reads all pages of the uploaded PDF.
2. **Skill extraction** — spaCy noun chunks + tokens + entities matched against `app/services/skill_patterns.jsonl` (plus built-in fallback dictionary), then normalized (`react.js` → `React`, `postgres` → `PostgreSQL`, `k8s` → `Kubernetes`, …).
3. **Semantic scoring** — `all-MiniLM-L6-v2` embeds resume text and job text (title + description + required skills); cosine similarity → `match_score` in [0, 1]. Runs in a thread executor to avoid blocking the event loop.
4. **Skill gap** — set difference between job required skills and extracted resume skills.

To enrich skills: append lines to `skill_patterns.jsonl` in the form `{"label": "SKILL", "pattern": "skill name"}` (lowercase).

---

## Frontend Architecture (React + Vite)

Routes:
- `/` — role-based redirect; `/login`, `/register`
- Candidate: `/candidate/jobs`, `/candidate/jobs/:id` (apply), `/candidate/applications`
- Recruiter: `/recruiter/jobs`, `/recruiter/jobs/create`, `/recruiter/jobs/:id` (ranked applicants — the core “wow” screen)
- Admin: `/admin` (stats + users + jobs)

Auth: tokens in localStorage; axios interceptor auto-refreshes on 401. Role-guarded routes via `ProtectedRoute`.

---

## Project Structure

```
recruitment-platform/
├── backend/
│   ├── app/
│   │   ├── api/v1/        # auth.py, jobs.py, applications.py, admin.py
│   │   ├── core/          # config.py, database.py, security.py
│   │   ├── models/        # user.py, job.py, application.py
│   │   ├── schemas/       # auth.py, job.py, application.py, resume.py
│   │   ├── services/      # resume_parser.py, match_scorer.py, skill_patterns.jsonl
│   │   └── main.py
│   ├── alembic/           # migrations (env.py is wired to app metadata)
│   ├── tests/             # test_smoke.py (logic-level tests)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/               # App.jsx, api/, contexts/, components/, pages/
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml
├── README.md
└── CLAUDE.md
```

---

## Running Locally

**With Docker (recommended):**
```bash
docker compose up --build
# Frontend → http://localhost:5173   Backend → http://localhost:8000/docs
```

**Without Docker:**
```bash
# Postgres
docker run -d --name pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=recruitment -p 5432:5432 postgres:16-alpine

# Backend
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env            # then edit SECRET_KEY
uvicorn app.main:app --reload   # → http://localhost:8000/docs

# Frontend
cd frontend
npm install
npm run dev                     # → http://localhost:5173
```

**Tests:** `cd backend && pytest` (logic-level smoke tests; API integration tests need Postgres).

**Env vars:** `DATABASE_URL`, `SECRET_KEY` (min 32 chars — change from default!), `DEBUG`, `UPLOAD_DIR`, `VITE_API_URL` (frontend).

---

## Security Notes

- Passwords: bcrypt via passlib. JWT: HS256 access (30 min) + refresh (7 days).
- RBAC enforced with FastAPI dependencies on every protected endpoint; ownership checks on jobs/applications.
- Uploads: PDF-only, 10MB cap, random UUID filenames, stored outside the web root in `UPLOAD_DIR`.
- **Before deploying:** set a real `SECRET_KEY`, set `DEBUG=false`, restrict CORS origins.

---

## Known MVP Limitations / Next Steps

1. **Alembic autogenerate** — first migration not yet generated; run `alembic revision --autogenerate -m "initial"` against a live DB (app also auto-creates tables on startup for dev).
2. **Scoring is inline** — concurrent large uploads will be slow; add a background worker (e.g. Redis + Celery/RQ) when needed.
3. **spaCy model** — Docker ships `en_core_web_sm` for image size; `en_core_web_lg` gives better NER locally.
4. **No CI yet** — add GitHub Actions (pytest + frontend build) when pushing to GitHub.
5. Role checks compare enum `.value` — keep this pattern when adding endpoints (`current_user.role.value`).

---

## References

- FastAPI, SQLAlchemy 2.0 async, sentence-transformers, spaCy, PyMuPDF, React Router docs.
