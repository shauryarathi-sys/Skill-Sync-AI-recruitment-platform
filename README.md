# \# SkillSync — AI-Powered Recruitment Platform

# 

# \[!\[CI](https://github.com/shauryarathi-sys/Skill-Sync-AI-recruitment-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/shauryarathi-sys/Skill-Sync-AI-recruitment-platform/actions/workflows/ci.yml)

# 

# Semantic resume-to-job matching: upload a PDF resume and get an AI match score

# plus evidence-quoted requirement breakdowns against a job description — based on

# \*\*meaning\*\* (sentence embeddings), not keyword counting.

# 

# \## The Problem

# 

# Recruiters screening hundreds of resumes manually is slow and inconsistent.

# Keyword filters miss qualified candidates who phrase things differently

# (“built REST APIs” vs “API development experience”) and over-select

# unqualified candidates who stuff buzzwords.

# 

# \## What It Does

# 

# \- \*\*Candidates\*\* browse jobs, upload a PDF resume, and apply. The system

# &#x20; parses the resume (PyMuPDF), extracts skills via NLP (spaCy), and computes an

# &#x20; explainable semantic match score.

# \- \*\*Explainable AI Matching\*\* — sentence embeddings (`sentence-transformers` / `all-MiniLM-L6-v2`)

# &#x20; map each job requirement to the exact evidence sentence in the candidate's resume,

# &#x20; quoting the matching experience alongside match similarity percentages.

# \- \*\*Recruiters\*\* post jobs and instantly see applicants \*\*ranked by match score\*\*,

# &#x20; with extracted skills, missing skills, and evidence-quoted requirement breakdowns per candidate.

# &#x20; Status workflow: pending → reviewed → shortlisted → rejected / hired.

# \- \*\*Admins\*\* get platform stats and user/job oversight.

# \- \*\*Auth\*\* — JWT access + refresh tokens with role-based access control (candidate / recruiter / admin).

# 

# \## System Architecture

# 

# ```mermaid

# graph TD

# &#x20;   %% Client Layer

# &#x20;   subgraph Client \["Client Layer (React 18 + Vite)"]

# &#x20;       UI\["React SPA / CSS Components"]

# &#x20;       CandidateView\["Candidate Portal (Browse Jobs, Apply + PDF Upload)"]

# &#x20;       RecruiterView\["Recruiter Dashboard (Ranked Candidates + 'Why this score?')"]

# &#x20;       AdminView\["Admin Analytics Dashboard"]

# &#x20;       UI --> CandidateView \& RecruiterView \& AdminView

# &#x20;   end

# 

# &#x20;   %% API Layer

# &#x20;   subgraph API \["Backend API Layer (FastAPI)"]

# &#x20;       JWT\["JWT Authentication (python-jose + passlib)"]

# &#x20;       RBAC\["RBAC Middleware (Candidate / Recruiter / Admin)"]

# &#x20;       Routes\["API Endpoints (/api/v1/auth, /jobs, /applications, /admin)"]

# &#x20;       CandidateView \& RecruiterView \& AdminView -->|REST / JSON| JWT --> RBAC --> Routes

# &#x20;   end

# 

# &#x20;   %% Processing \& NLP Layer

# &#x20;   subgraph NLP \["Resume Processing \& NLP Pipeline"]

# &#x20;       PDF\["PyMuPDF (fitz)<br/>PDF Text Extraction"]

# &#x20;       Cleaner\["Text Sanitization \& Sentence Splitter"]

# &#x20;       SpaCy\["spaCy NER \& Pattern Matcher<br/>(en\_core\_web\_sm)"]

# &#x20;       Norm\["Skill Normalizer<br/>(Canonical Tech Taxonomy)"]

# &#x20;       PDF --> Cleaner --> SpaCy --> Norm

# &#x20;   end

# 

# &#x20;   %% Semantic AI Engine

# &#x20;   subgraph AI \["Semantic Matching \& Scoring Engine"]

# &#x20;       SBERT\["sentence-transformers<br/>(all-MiniLM-L6-v2)"]

# &#x20;       Embedder\["Batch Sentence Matrix Encoder"]

# &#x20;       Cosine\["Cosine Similarity Matrix"]

# &#x20;       Explainer\["Evidence-Aware Requirement Matcher"]

# &#x20;       SBERT --> Embedder --> Cosine --> Explainer

# &#x20;   end

# 

# &#x20;   %% Database Layer

# &#x20;   subgraph DB \["Database Layer (PostgreSQL 16)"]

# &#x20;       Postgres\[(PostgreSQL 16 Database)]

# &#x20;       ORM\["SQLAlchemy 2.0 Async ORM"]

# &#x20;       Alembic\["Alembic Migrations"]

# &#x20;       ORM --> Postgres

# &#x20;       Alembic --> Postgres

# &#x20;   end

# 

# &#x20;   %% Data Flow Connections

# &#x20;   Routes -->|PDF Upload| PDF

# &#x20;   Norm -->|Extracted Skills| Embedder

# &#x20;   Routes -->|Job Spec \& Resume Sentences| Embedder

# &#x20;   Explainer -->|Match Score + Requirement Evidence| ORM

# &#x20;   Routes -->|Read Ranked Applicants| ORM

# ```

# 

# \### Data Pipeline \& Matching Logic

# 

# 1\. \*\*PDF Ingestion \& Text Extraction:\*\* PyMuPDF (`fitz`) parses the raw PDF stream into cleaned text buffers.

# 2\. \*\*Entity \& Skill Extraction:\*\* spaCy extracts technical noun chunks and matches token patterns against a tech taxonomy dictionary (normalising aliases such as `React.js` → `React`, `K8s` → `Kubernetes`, …).

# 3\. \*\*Sentence Chunking \& Requirement Parsing:\*\* Resume text is split into clean sentence chunks, while job descriptions and required skills are compiled into target requirement units.

# 4\. \*\*Sentence-BERT Vectorization:\*\* `all-MiniLM-L6-v2` encodes candidate resumes and job specifications into 384-dimensional dense vector embeddings.

# 5\. \*\*Cosine Similarity \& Evidence Alignment:\*\* Pairwise cosine similarity matrix operations match each requirement against candidate sentences, extracting exact textual evidence quotes alongside match scores.

# 

# \## Benchmark Evaluation Results

# 

# We evaluate our semantic matcher against a human-labelled benchmark dataset

# (6 candidate resumes × 3 distinct roles):

# 

# | Metric | Result | Target |

# |---|---|---|

# | \*\*Mean Spearman Rank Correlation ($\\rho$)\*\* | \*\*0.8989\*\* | > 0.80 |

# | \*\*Mean Pairwise Ranking Accuracy\*\* | \*\*100.0%\*\* (31/31 pairs) | > 90% |

# | \*\*Evaluated Roles\*\* | 3 (Backend, Frontend, Data Analyst) | — |

# 

# \*To reproduce locally:\* `docker compose exec backend python -m app.eval.runner`

# 

# \## Tech Stack

# 

# | Layer | Technology |

# |---|---|

# | Backend | FastAPI, Python 3.12 |

# | Database | PostgreSQL 16 (SQLAlchemy 2.0 async + Alembic migrations) |

# | AI/NLP | sentence-transformers (`all-MiniLM-L6-v2`), spaCy (`en\_core\_web\_sm`), PyMuPDF |

# | Frontend | React 18 + Vite, React Router, Axios |

# | Testing \& CI | pytest, GitHub Actions |

# | Auth | JWT + bcrypt, RBAC |

# | Infra | Docker Compose |

# 

# \## Quick Start

# 

# ```bash

# \# Option A — Docker (recommended)

# docker compose up -d --build

# \# Frontend: http://localhost:5173   API docs: http://localhost:8000/docs

# 

# \# Option B — manual local setup

# docker run -d --name pg -e POSTGRES\_PASSWORD=postgres -e POSTGRES\_DB=recruitment -p 5432:5432 postgres:16-alpine

# 

# cd backend

# python -m venv venv \&\& source venv/bin/activate   # Windows: venv\\Scripts\\activate

# pip install -r requirements.txt

# python -m spacy download en\_core\_web\_sm

# cp .env.example .env   # set a real SECRET\_KEY

# uvicorn app.main:app --reload

# 

# cd ../frontend

# npm install \&\& npm run dev

# ```

# 

# \## Try the Core Flow

# 

# 1\. Register a \*\*recruiter\*\*, post a job (e.g. “Backend Engineer — FastAPI, PostgreSQL, Docker”).

# 2\. Register a \*\*candidate\*\*, apply with a PDF resume mentioning those skills.

# 3\. Open the job as the recruiter: applicants appear ranked by % match, with their extracted skills, missing skills, and an expandable \*\*“Why this score?”\*\* evidence quote breakdown.

