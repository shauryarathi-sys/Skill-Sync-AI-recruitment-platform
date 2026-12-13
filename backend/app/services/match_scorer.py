import re
from sentence_transformers import SentenceTransformer
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Dict, List, Optional, Sequence
import asyncio

from app.models.job import Job
from app.models.application import Application
from app.core.config import settings


# Load model once at module level
_model = None

# A requirement counts as "matched" when its closest resume sentence
# reaches this cosine similarity (embeddings are L2-normalized, so a
# plain dot product is the cosine similarity).
MATCH_THRESHOLD = 0.50

MAX_SENTENCE_LEN = 300
MIN_SENTENCE_LEN = 15
MAX_EXCERPT_LEN = 220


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


def _truncate(text: str, max_len: int) -> str:
    text = text.strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0].strip()
    return cut if cut else text[:max_len]


def _contains_term(text: str, term: str) -> bool:
    """
    True when `term` appears in `text` as a standalone token/phrase.
    Uses alphanumeric lookarounds instead of \\b so terms ending in
    symbols (e.g. "C++") still match correctly.
    """
    term = (term or "").strip().lower()
    if not term:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
    return re.search(pattern, (text or "").lower()) is not None


# Common-spelling variants so evidence search finds "Postgres" in a resume
# when the job asks for "PostgreSQL" (extraction already normalises these,
# but the raw sentence still contains the original spelling).
_SKILL_ALIASES = {
    "postgresql": ["postgres"],
    "postgres": ["postgresql"],
    "node.js": ["nodejs"],
    "next.js": ["nextjs"],
    "vue.js": ["vuejs"],
    "kubernetes": ["k8s"],
    "rest api": ["restful api", "rest apis"],
}


def _contains_any_term(text: str, term: str) -> bool:
    """_contains_term for the term itself plus its known spelling variants."""
    term = (term or "").strip().lower()
    variants = [term] + _SKILL_ALIASES.get(term, [])
    return any(_contains_term(text, variant) for variant in variants)


def split_into_sentences(text: str, min_len: int = MIN_SENTENCE_LEN,
                         max_len: int = MAX_SENTENCE_LEN) -> List[str]:
    """
    Split free text (resume or job description) into sentence-like chunks.

    Handles the shapes resume text actually comes in: newline-separated
    lines, bullet lists (cleaned to spaces), and long comma/semicolon
    packed skill blocks (split on ';' when a chunk is very long).
    Order-preserving deduplication.
    """
    if not text:
        return []

    # Normalise bullet separators to sentence boundaries.
    text = re.sub(r"[•·▪◦]", ". ", text)

    chunks: List[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = re.split(r"(?<=[.!?])\s+", line)
        for part in parts:
            part = part.strip(" \t-–—*")
            if len(part) > 240:
                # Long packed segment (often a header/skill block): split on
                # ';' first, then on commas if a piece is still very long.
                # This stops one giant header blob from becoming a single
                # "sentence" that can out-embed real evidence sentences.
                for sub in part.split(";"):
                    sub = sub.strip()
                    if not sub:
                        continue
                    if len(sub) > 240:
                        for piece in sub.split(","):
                            piece = piece.strip()
                            if piece:
                                chunks.append(piece)
                    else:
                        chunks.append(sub)
            elif part:
                chunks.append(part)

    seen = set()
    result: List[str] = []
    for chunk in chunks:
        cleaned = re.sub(r"\s+", " ", chunk).strip()
        if len(cleaned) < min_len:
            continue
        key = cleaned.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(_truncate(cleaned, max_len))
    return result


def build_requirements(description: str, required_skills: Sequence[str]) -> List[Dict]:
    """
    Build the list of job requirements to explain: every required skill
    plus every sentence of the job description, deduplicated.
    """
    requirements: List[Dict] = []
    seen = set()

    for skill in required_skills or []:
        text = (skill or "").strip()
        if not text:
            continue
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        requirements.append({"text": _truncate(text, MAX_SENTENCE_LEN), "source": "required_skill"})

    for sentence in split_into_sentences(description or "", min_len=25):
        key = sentence.lower()
        if key in seen:
            continue
        seen.add(key)
        requirements.append({"text": sentence, "source": "description"})

    return requirements


def requirement_embedding_text(requirement: Dict) -> str:
    """
    Text actually embedded for a requirement.

    A lone skill word ("Python") embeds poorly against full resume
    sentences, so skills are embedded in context ("Experience with
    Python"). Display text stays the bare skill name; only the
    embedding input changes. Description sentences embed as-is.
    """
    text = (requirement.get("text") or "").strip()
    if requirement.get("source") == "required_skill" and text:
        return f"Experience with {text}"
    return text


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    if matrix.size == 0:
        return matrix
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


def compute_requirement_matches(
    resume_sentences: Sequence[str],
    requirements: Sequence[Dict],
    resume_embeddings: Optional[np.ndarray],
    requirement_embeddings: Optional[np.ndarray],
    extracted_skills: Optional[Sequence[str]] = None,
    resume_text: str = "",
    threshold: float = MATCH_THRESHOLD,
) -> List[Dict]:
    """
    For each job requirement, find the most similar resume sentence.

    Pure function (no model loading): embeddings in, explanation dicts out.
    A required skill also counts as matched when it is literally present
    in the extracted skills / resume text, even if the embedding
    similarity of a one-word skill against a long sentence is modest.

    Evidence selection for required skills prefers sentences that
    actually contain the skill term (closest such sentence wins), so the
    quoted evidence names the skill instead of an unrelated header chunk
    that merely embedded nearby.

    Returns dicts: {requirement, source, resume_excerpt, similarity, status}
    where status is "matched" or "gap" and resume_excerpt is None for gaps.
    """
    extracted_lower = {s.lower().strip() for s in (extracted_skills or [])}
    resume_lower = (resume_text or "").lower()

    def skill_present(skill: str) -> bool:
        s = skill.lower().strip()
        if s in extracted_lower:
            return True
        return _contains_term(resume_lower, s)

    has_embeddings = (
        resume_embeddings is not None
        and requirement_embeddings is not None
        and len(resume_sentences) > 0
        and len(requirements) > 0
        and np.asarray(resume_embeddings).size > 0
        and np.asarray(requirement_embeddings).size > 0
    )

    matches: List[Dict] = []
    similarity_matrix = None
    if has_embeddings:
        resume_matrix = _normalize_rows(np.asarray(resume_embeddings, dtype=float))
        req_matrix = _normalize_rows(np.asarray(requirement_embeddings, dtype=float))
        # (num_requirements x num_resume_sentences) cosine similarities
        similarity_matrix = req_matrix @ resume_matrix.T

    for i, req in enumerate(requirements):
        best_sentence = None
        similarity = 0.0

        if has_embeddings:
            row = similarity_matrix[i]
            chosen_idx = int(np.argmax(row))
            if req.get("source") == "required_skill":
                containing = [
                    idx for idx, sentence in enumerate(resume_sentences)
                    if _contains_any_term(sentence, req["text"])
                ]
                if containing:
                    chosen_idx = max(containing, key=lambda idx: row[idx])
            similarity = float(max(-1.0, min(1.0, row[chosen_idx])))
            best_sentence = resume_sentences[chosen_idx]
        elif req.get("source") == "required_skill":
            # No embeddings available: fall back to a sentence naming the skill.
            for sentence in resume_sentences:
                if _contains_any_term(sentence, req["text"]):
                    best_sentence = sentence
                    break

        matched = similarity >= threshold
        if req.get("source") == "required_skill" and skill_present(req["text"]):
            matched = True

        matches.append({
            "requirement": req["text"],
            "source": req.get("source", "description"),
            "resume_excerpt": _truncate(best_sentence, MAX_EXCERPT_LEN) if (matched and best_sentence) else None,
            "similarity": round(similarity, 4),
            "status": "matched" if matched else "gap",
        })

    return matches


async def compute_match_score(application_id: str, db: AsyncSession) -> Dict:
    """
    Compute semantic match score between resume and job description.

    The overall match_score keeps its original meaning (full-text cosine
    similarity). Additionally returns requirement_matches: an explainable
    breakdown mapping each job requirement to its closest resume sentence.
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

    skill_gap = compute_skill_gap(job.required_skills, application.extracted_skills)

    if not resume_text.strip() or not job_text.strip():
        return {"match_score": 0.0, "skill_gap": skill_gap, "requirement_matches": []}

    # Build explanation inputs
    resume_sentences = split_into_sentences(resume_text)
    requirements = build_requirements(job.description, job.required_skills)

    # Encode everything in ONE batch: [full resume, full job, *resume sentences, *requirements]
    model = get_model()
    texts_to_encode = (
        [resume_text, job_text]
        + list(resume_sentences)
        + [requirement_embedding_text(r) for r in requirements]
    )

    def encode_texts():
        return model.encode(texts_to_encode, convert_to_numpy=True, normalize_embeddings=True)

    embeddings = await asyncio.get_event_loop().run_in_executor(None, encode_texts)
    embeddings = np.asarray(embeddings)

    # Overall score (unchanged semantics)
    match_score = compute_cosine_similarity(embeddings[0], embeddings[1])
    match_score = max(0.0, min(1.0, match_score))

    # Explanation matrices
    offset = 2
    resume_embeddings = embeddings[offset:offset + len(resume_sentences)]
    requirement_embeddings = embeddings[offset + len(resume_sentences):]

    requirement_matches = compute_requirement_matches(
        resume_sentences=resume_sentences,
        requirements=requirements,
        resume_embeddings=resume_embeddings,
        requirement_embeddings=requirement_embeddings,
        extracted_skills=application.extracted_skills,
        resume_text=resume_text,
    )

    return {
        "match_score": round(match_score, 4),
        "skill_gap": skill_gap,
        "requirement_matches": requirement_matches,
    }
