from sentence_transformers import SentenceTransformer
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Dict, List
import asyncio
from functools import lru_cache

from app.models.job import Job
from app.models.application import Application
from app.core.config import settings


# Load model once at module level
_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def compute_cosine_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
    """Compute cosine similarity between two embeddings."""
    dot_product = np.dot(embedding1, embedding2)
    norm1 = np.linalg.norm(embedding1)
    norm2 = np.linalg.norm(embedding2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot_product / (norm1 * norm2))


def compute_skill_gap(job_skills: List[str], resume_skills: List[str]) -> List[str]:
    """Compute missing skills - skills in job but not in resume."""
    job_skills_normalized = {s.lower().strip() for s in job_skills}
    resume_skills_normalized = {s.lower().strip() for s in resume_skills}
    missing = job_skills_normalized - resume_skills_normalized
    return sorted(list(missing))


async def compute_match_score(application_id: str, db: AsyncSession) -> Dict:
    """
    Compute semantic match score between resume and job description.
    Returns dict with match_score (0-1) and skill_gap.
    """
    # Fetch application with job
    result = await db.execute(
        select(Application)
        .options(selectinload(Application.job))
        .where(Application.id == application_id)
    )
    application = result.scalar_one_or_none()
    if not application:
        raise ValueError(f"Application {application_id} not found")

    job = application.job
    if not job:
        raise ValueError("Job not found for application")

    # Get texts
    resume_text = application.resume_text or ""
    job_text = f"{job.title}. {job.description}. Required skills: {', '.join(job.required_skills)}"

    if not resume_text.strip() or not job_text.strip():
        return {"match_score": 0.0, "skill_gap": job.required_skills}

    # Compute embeddings (run in thread pool to avoid blocking)
    model = get_model()

    def encode_texts():
        return model.encode([resume_text, job_text], convert_to_numpy=True, normalize_embeddings=True)

    embeddings = await asyncio.get_event_loop().run_in_executor(None, encode_texts)
    resume_embedding, job_embedding = embeddings[0], embeddings[1]

    # Compute similarity
    match_score = compute_cosine_similarity(resume_embedding, job_embedding)

    # Clamp to [0, 1]
    match_score = max(0.0, min(1.0, match_score))

    # Compute skill gap
    skill_gap = compute_skill_gap(job.required_skills, application.extracted_skills)

    return {
        "match_score": round(match_score, 4),
        "skill_gap": skill_gap,
    }