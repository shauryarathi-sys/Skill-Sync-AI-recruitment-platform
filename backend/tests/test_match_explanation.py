"""Tests for explainable scoring helpers.

These exercise the pure functions (sentence splitting, requirement
building, best-match selection) with hand-made embeddings, so no
embedding model download is needed.
"""
import numpy as np

from app.services.match_scorer import (
    build_requirements,
    compute_requirement_matches,
    split_into_sentences,
)


def test_split_into_sentences_basic():
    text = "Built REST APIs with Python. Used Docker for deployment.\nThird line here is long enough."
    sentences = split_into_sentences(text)
    assert "Built REST APIs with Python." in sentences
    assert "Used Docker for deployment." in sentences


def test_split_into_sentences_dedupes_and_filters_short():
    text = "Short\nBuilt REST APIs with Python and FastAPI.\nBuilt REST APIs with Python and FastAPI."
    sentences = split_into_sentences(text)
    assert sentences == ["Built REST APIs with Python and FastAPI."]


def test_split_into_sentences_bullets_become_sentences():
    text = "• Built REST APIs with Python\n• Deployed services using Docker containers"
    sentences = split_into_sentences(text)
    assert any("Built REST APIs" in s for s in sentences)
    assert any("Docker containers" in s for s in sentences)


def test_build_requirements_skills_first_and_deduped():
    reqs = build_requirements(
        "We need strong Python skills for backend work. Kubernetes experience is a plus for this role.",
        ["Python", "kubernetes", "Python"],
    )
    texts = [r["text"] for r in reqs]
    sources = [r["source"] for r in reqs]
    assert texts[0] == "Python"
    assert sources[0] == "required_skill"
    assert texts.count("Python") == 1
    assert "kubernetes" in texts
    assert any(r["source"] == "description" for r in reqs)


def _embeddings():
    # Resume sentence 0 ~ "python backend", sentence 1 ~ "docker deployment"
    resume_emb = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    # Requirement 0 matches sentence 0, requirement 1 matches nothing well
    req_emb = np.array([[0.99, 0.1, 0.0], [0.0, 0.05, 1.0]])
    return resume_emb, req_emb


def test_requirement_matches_picks_best_sentence():
    resume_emb, req_emb = _embeddings()
    matches = compute_requirement_matches(
        resume_sentences=["Built Python backend services", "Deployed with Docker"],
        requirements=[
            {"text": "Python", "source": "required_skill"},
            {"text": "Kubernetes orchestration experience", "source": "description"},
        ],
        resume_embeddings=resume_emb,
        requirement_embeddings=req_emb,
        extracted_skills=["Python"],
        resume_text="Built Python backend services. Deployed with Docker.",
    )
    assert matches[0]["status"] == "matched"
    assert matches[0]["resume_excerpt"] == "Built Python backend services"
    assert matches[0]["similarity"] > 0.9
    assert matches[1]["status"] == "gap"
    assert matches[1]["resume_excerpt"] is None


def test_requirement_matches_skill_presence_overrides_low_similarity():
    # Skill present in extracted skills but embedding similarity is low:
    # should still count as matched (one-word skills embed poorly).
    matches = compute_requirement_matches(
        resume_sentences=["Some unrelated sentence about teamwork"],
        requirements=[{"text": "Docker", "source": "required_skill"}],
        resume_embeddings=np.array([[0.0, 0.0, 1.0]]),
        requirement_embeddings=np.array([[1.0, 0.0, 0.0]]),
        extracted_skills=["Docker"],
        resume_text="Some unrelated sentence about teamwork",
    )
    assert matches[0]["status"] == "matched"
    assert matches[0]["similarity"] == 0.0


def test_requirement_matches_no_embeddings_all_gap():
    matches = compute_requirement_matches(
        resume_sentences=[],
        requirements=[{"text": "Python", "source": "required_skill"}],
        resume_embeddings=None,
        requirement_embeddings=None,
        extracted_skills=[],
        resume_text="",
    )
    assert matches[0]["status"] == "gap"
    assert matches[0]["resume_excerpt"] is None
