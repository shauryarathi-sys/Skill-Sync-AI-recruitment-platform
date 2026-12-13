# SkillSync — AI-Powered Recruitment Platform

[![CI](https://github.com/shauryarathi-sys/Skill-Sync-AI-recruitment-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/shauryarathi-sys/Skill-Sync-AI-recruitment-platform/actions/workflows/ci.yml)

Semantic resume-to-job matching: upload a PDF resume and get an AI match score
plus evidence-quoted requirement breakdowns against a job description — based on
**meaning** (sentence embeddings), not keyword counting.

## The Problem

Recruiters screening hundreds of resumes manually is slow and inconsistent.
Keyword filters miss qualified candidates who phrase things differently
(“built REST APIs” vs “API development experience”) and over-select
unqualified candidates who stuff buzzwords.

## What It Does

- **Candidates** browse jobs, upload a PDF resume, and apply. The system
  parses the resume (PyMuPDF), extracts skills via NLP (spaCy), and computes an
  explainable semantic match score.
- **Explainable AI Matching** — sentence embeddings (`sentence-transformers` / `all-MiniLM-L6-v2`)
  map each job requirement to the exact evidence sentence in the candidate's resume,
  quoting the matching experience alongside match similarity percentages.
- **Recruiters** post jobs and instantly see applicants **ranked by match score**,
  with extracted skills, missing skills, and evidence-quoted requirement breakdowns per candidate.
  Status workflow: pending → reviewed → shortlisted → rejected / hired.
- **Admins** get platform stats and user/job oversight.
- **Auth** — JWT access + refresh tokens with role-based access control (candidate / recruiter / admin).

## Benchmark Evaluation Results

We evaluate our semantic matcher against a human-labelled benchmark dataset
(6 candidate resumes × 3 distinct roles):

| Metric | Result | Target |
|---|---|---|
| **Mean Spearman Rank Correlation ($\rho$)** | **0.8989** | > 0.80 |
| **Mean Pairwise Ranking Accuracy** | **100.0%** (31/31 pairs) | > 90% |
| **Evaluated Roles** | 3 (Backend, Frontend, Data Analyst) | — |

*To reproduce locally:* `docker compose exec backend python -m app.eval.runner`

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI, Python 3.12 |
| Database | PostgreSQL 16 (SQLAlchemy 2.0 async + Alembic migrations) |
| AI/NLP | sentence-transformers (`all-MiniLM-L6-v2`), spaCy (`en_core_web_sm`), PyMuPDF |
| Frontend | React 18 + Vite, React Router, Axios |
| Testing & CI | pytest, GitHub Actions |
| Auth | JWT + bcrypt, RBAC |
| Infra | Docker Compose |

## Quick Start

```bash
# Option A — Docker (recommended)
docker compose up -d --build
# Frontend: http://localhost:5173   API docs: http://localhost:8000/docs

# Option B — manual local setup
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

1. Register a **recruiter**, post a job (e.g. “Backend Engineer — FastAPI, PostgreSQL, Docker”).
2. Register a **candidate**, apply with a PDF resume mentioning those skills.
3. Open the job as the recruiter: applicants appear ranked by % match, with their extracted skills, missing skills, and a expandable **“Why this score?”** evidence quote breakdown.

## Project Structure

```
.github/
  workflows/ci.yml   # GitHub Actions CI workflow
backend/
  app/
    api/v1/          # Auth, Jobs, Applications, Admin endpoints
    core/            # Config, Database engine, Security (JWT/RBAC)
    eval/            # Benchmark dataset, ranking metrics, eval runner
    models/          # SQLAlchemy async models
    schemas/         # Pydantic v2 schemas
    services/        # PyMuPDF text extraction, spaCy NLP skills, SBERT matcher
    main.py          # FastAPI app entry point
  alembic/           # Database migration scripts
  tests/             # Pytest unit & evaluation metrics tests
frontend/            # React SPA (Role-guarded routes, AuthContext, Axios client)
docker-compose.yml
CLAUDE.md            # Architecture specs and developer notes
```
