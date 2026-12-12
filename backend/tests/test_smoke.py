"""Smoke tests — run with `pytest` from the backend/ directory.

These cover the pure-logic pieces (skill-gap, cosine similarity) and
import sanity. API integration tests need a running Postgres.
"""
from app.services.match_scorer import compute_skill_gap, compute_cosine_similarity
import numpy as np


def test_skill_gap_basic():
    gap = compute_skill_gap(["Python", "Docker", "Kubernetes"], ["python", "docker"])
    assert gap == ["kubernetes"]


def test_skill_gap_empty_when_all_present():
    assert compute_skill_gap(["Python"], ["Python"]) == []


def test_cosine_similarity_identical():
    v = np.array([1.0, 0.0, 0.0])
    assert abs(compute_cosine_similarity(v, v) - 1.0) < 1e-9


def test_cosine_similarity_orthogonal():
    a = np.array([1.0, 0.0])
    b = np.array([0.0, 1.0])
    assert compute_cosine_similarity(a, b) == 0.0


def test_app_imports():
    from app.main import app
    assert app.title
