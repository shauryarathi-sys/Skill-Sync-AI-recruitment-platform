"""Tests for explainable scoring evidence selection (Option A).

Pure-logic tests with hand-made embeddings — no model download needed.
Covers the behaviour that fixed the header-blob evidence problem:
  * skills embed in context ("Experience with Python")
  * evidence for a required skill prefers a sentence naming the skill
  * spelling variants ("Postgres" for "PostgreSQL") count as evidence
  * very long comma-packed resume lines are split into pieces
"""
import numpy as np

from app.services.match_scorer import (
    _contains_any_term,
    build_requirements,
    compute_requirement_matches,
    requirement_embedding_text,
    split_into_sentences,
)

# "Experience with Python" — closest embedding is the header blob (index 1),
# but only index 0 actually mentions Python.
HEADER = "Shaurya Rathi, SRM University, Chennai, 8791460487, B.Tech CSE 2027"
EVIDENCE = "Built REST APIs with Python and FastAPI serving daily requests"
WORK = "Shipped internal dashboards used by the operations team every week"


def test_requirement_embedding_text_wraps_skills_only():
    assert requirement_embedding_text(
        {"text": "Python", "source": "required_skill"}
    ) == "Experience with Python"
    assert requirement_embedding_text(
        {"text": "We need REST API experience.", "source": "description"}
    ) == "We need REST API experience."


def test_evidence_prefers_sentence_naming_the_skill():
    sentences = [EVIDENCE, HEADER, WORK]
    resume_emb = np.array([
        [0.90, 0.10, 0.00],
        [0.95, 0.05, 0.00],  # header embeds closer but names no skill
        [0.10, 0.20, 0.90],
    ])
    req_emb = np.array([[1.0, 0.0, 0.0]])
    matches = compute_requirement_matches(
        resume_sentences=sentences,
        requirements=[{"text": "Python", "source": "required_skill"}],
        resume_embeddings=resume_emb,
        requirement_embeddings=req_emb,
        extracted_skills=["Python"],
        resume_text=" ".join(sentences),
    )
    assert matches[0]["status"] == "matched"
    assert matches[0]["resume_excerpt"] == EVIDENCE


def test_evidence_matches_spelling_alias():
    assert _contains_any_term("Experienced with Postgres databases", "PostgreSQL")
    assert _contains_any_term("Deployed on K8s clusters", "Kubernetes")
    assert not _contains_any_term("Worked on Python scripts", "Docker")


def test_long_comma_packed_line_is_split():
    header = (
        "Shaurya Rathi, SRM Institute of Science and Technology, Kattankulathur, Chennai, "
        "shaurya@example.com, 8791460487, B.Tech Computer Science and Engineering 2027, "
        "Software Engineering specialization, Address 4C 4th floor Green Pearl Apartments Potheri, "
        "Summary Enthusiastic software engineer with strong interest in scalable backend systems"
    )
    assert len(header) > 240  # would previously stay one giant "sentence"
    sentences = split_into_sentences(header + "\nBuilt REST APIs with Python and FastAPI.")
    assert len(sentences) >= 3
    assert all(len(s) <= 300 for s in sentences)
    assert any("Built REST APIs with Python" in s for s in sentences)


def test_description_requirement_uses_plain_best_match():
    # Non-skill requirements are unaffected: pure best-match selection.
    sentences = [WORK, EVIDENCE]
    resume_emb = np.array([[1.0, 0.0], [0.0, 1.0]])
    req_emb = np.array([[0.9, 0.1]])
    matches = compute_requirement_matches(
        resume_sentences=sentences,
        requirements=[{"text": "internal dashboard experience", "source": "description"}],
        resume_embeddings=resume_emb,
        requirement_embeddings=req_emb,
        extracted_skills=[],
        resume_text=" ".join(sentences),
    )
    assert matches[0]["status"] == "matched"
    assert matches[0]["resume_excerpt"] == WORK


def test_build_requirements_shape_unchanged():
    reqs = build_requirements("We need strong Python skills for backend work.", ["Python"])
    assert reqs[0] == {"text": "Python", "source": "required_skill"}
    assert any(r["source"] == "description" for r in reqs)
