"""Unit tests for the evaluation metrics (pure logic, no model needed)."""
from app.eval.metrics import (
    aggregate,
    pairwise_accuracy,
    spearman_correlation,
    summarise_ranking,
)


def test_spearman_perfect_agreement():
    human = {"a": 3, "b": 2, "c": 1, "d": 0}
    model = {"a": 0.9, "b": 0.7, "c": 0.4, "d": 0.1}
    assert spearman_correlation(human, model) == 1.0


def test_spearman_perfect_disagreement():
    human = {"a": 3, "b": 2, "c": 1, "d": 0}
    model = {"a": 0.1, "b": 0.4, "c": 0.7, "d": 0.9}
    assert spearman_correlation(human, model) == -1.0


def test_spearman_all_tied_model_is_zero():
    human = {"a": 3, "b": 1}
    model = {"a": 0.5, "b": 0.5}
    assert spearman_correlation(human, model) == 0.0


def test_spearman_handles_ties():
    human = {"a": 3, "b": 3, "c": 0}
    model = {"a": 0.9, "b": 0.8, "c": 0.1}
    rho = spearman_correlation(human, model)
    assert 0.8 < rho <= 1.0


def test_pairwise_accuracy_all_correct():
    human = {"a": 3, "b": 2, "c": 0}
    model = {"a": 0.9, "b": 0.5, "c": 0.1}
    acc, pairs, correct = pairwise_accuracy(human, model)
    assert pairs == 3 and correct == 3.0 and acc == 1.0


def test_pairwise_accuracy_model_tie_counts_half():
    human = {"a": 3, "b": 0}
    model = {"a": 0.5, "b": 0.5}
    acc, pairs, correct = pairwise_accuracy(human, model)
    assert pairs == 1 and correct == 0.5 and acc == 0.5


def test_pairwise_accuracy_ignores_human_ties():
    human = {"a": 2, "b": 2, "c": 0}
    model = {"a": 0.1, "b": 0.9, "c": 0.5}
    acc, pairs, correct = pairwise_accuracy(human, model)
    # Only a-vs-c and b-vs-c count; model gets a-vs-c wrong, b-vs-c right.
    assert pairs == 2 and correct == 1.0 and acc == 0.5


def test_summarise_and_aggregate():
    s1 = summarise_ranking({"a": 3, "b": 0}, {"a": 0.9, "b": 0.1})
    s2 = summarise_ranking({"a": 3, "b": 0}, {"a": 0.1, "b": 0.9})
    agg = aggregate([s1, s2])
    assert agg["jobs_evaluated"] == 2
    assert agg["mean_spearman_rho"] == 0.0  # (1.0 + -1.0) / 2
    assert agg["mean_pairwise_accuracy"] == 0.5
