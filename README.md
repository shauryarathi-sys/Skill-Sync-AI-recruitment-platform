# MatchHire AI — AI-Powered Recruitment Platform

Semantic resume-to-job matching: upload a PDF resume and get an AI match score
against a job description — based on **meaning** (sentence embeddings), not
keyword counting.

## The Problem

Recruiters screening hundreds of resumes manually is slow and inconsistent.
Keyword filters miss qualified candidates who phrase things differently
(“built REST APIs” vs “API development experience”) and over-select
unqualified candidates who stuff buzzwords.

## What It Does

- **Candidates** browse jobs, upload a PDF resume, and apply. The system
  parses the resume (PyMuPDF), extracts skills (spaCy), and stores them.
- **Semantic scoring** — `sentence-transformers` (`all-MiniLM-L6-v2`) embeds
  the resume and the job description; cosine similarity becomes the match
  score (0–100%). A skill-gap list (required skills not found in the resume)
  is stored alongside.
- **Recruiters** post jobs and instantly see applicants **ranked by match
  score**, with extracted skills and missing skills per candidate. Status
  workflow: pending → reviewed → shortlisted → rejected / hired.
- **Admins** get platform stats and user/job oversight.
- **Auth** — JWT access + refresh tokens with role-based access control
  (candidate / recruiter / admin).

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI, Python 3.12 |
| Database | PostgreSQL 16 (SQLAlchemy 2.0 async + Alembic) |
| AI/NLP | sentence-transformers, spaCy, PyMuPDF |
| Frontend | React 18 + Vite, React Router |
| Auth | JWT + bcrypt, RBAC |
| Infra | Docker Compose |

## Quick Start

```bash
# Option A — Docker (recommended)
docker compose up --build
# Frontend: http://localhost:5173   API docs: http://localhost:8000/docs

# Option B — manual
docker run -d --name pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=recruitment -p 5432:5432 postgres:16-alpine

cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env   # set a real SECRET_KEY
uvicorn app.main:app --reload

cd ../frontend
npm install && npm run dev
```

## Try the Core Flow

1. Register a **recruiter**, post a job (e.g. “Backend Engineer — FastAPI,
   PostgreSQL, Docker”).
2. Register a **candidate**, apply with a PDF resume mentioning those skills
   (phrased naturally — semantic matching handles paraphrases).
3. Open the job as the recruiter: applicants appear ranked by % match, with
   their extracted skills and any missing skills.

## Project Structure

```
backend/    FastAPI app (api, core, models, schemas, services, tests, alembic)
frontend/   React SPA (pages per role, AuthContext, axios client with refresh)
docker-compose.yml
CLAUDE.md   Architecture, schema, API reference, and roadmap
```

## Roadmap

- **Tier 1 (MVP)** — auth/RBAC, jobs, applications, PDF parsing, semantic
  scoring, ranked recruiter dashboard, admin view. ✅
- **Tier 2 (stretch, after Tier 1 is verified)** — candidate-facing match
  insight before applying, real-time notifications, visual skill-gap UI,
  background scoring worker, CI/CD.
