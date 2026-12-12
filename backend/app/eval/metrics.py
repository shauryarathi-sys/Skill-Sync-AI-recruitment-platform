"""
Ranking metrics for the evaluation harness.

Both metrics are pure functions on (human_labels, model_scores) dicts
keyed by candidate id, so they are unit-testable without the embedding
model and easy to reason about.

- Spearman rank correlation: do the model's rankings track the human
  rankings (ties handled by average ranks)?
- Pairwise ranking accuracy: of all candidate pairs the human rated
  differently, how often did the model order them correctly?
  (Tied model scores count as half a correct answer.)
"""
from typing import Dict, Iterable, Tuple


def _average_ranks(values: Dict[str, float]) -> Dict[str, float]:
    """Rank candidates by value (highest rank 1), ties get average ranks."""
    ordered = sorted(values.items(), key=lambda kv: kv[1], reverse=True)
    ranks: Dict[str, float] = {}
    i = 0
    while i < len(ordered):
        j = i
        while j + 1 < len(ordered) and ordered[j + 1][1] == ordered[i][1]:
            j += 1
        # positions i..j (0-based) share the average of ranks i+1..j+1
        avg_rank = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            ranks[ordered[k][0]] = avg_rank
        i = j + 1
    return ranks


def spearman_correlation(human: Dict[str, float], model: Dict[str, float]) -> float:
    """
    Spearman rho between human ranks and model ranks.
    Returns 0.0 when either side has no variance (all tied).
    """
    keys = [k for k in human if k in model]
    if len(keys) < 2:
        return 0.0
    human_ranks = _average_ranks({k: human[k] for k in keys})
    model_ranks = _average_ranks({k: model[k] for k in keys})

    n = float(len(keys))
    mean_h = sum(human_ranks.values()) / n
    mean_m = sum(model_ranks.values()) / n
    cov = sum((human_ranks[k] - mean_h) * (model_ranks[k] - mean_m) for k in keys)
    var_h = sum((human_ranks[k] - mean_h) ** 2 for k in keys)
    var_m = sum((model_ranks[k] - mean_m) ** 2 for k in keys)
    if var_h == 0 or var_m == 0:
        return 0.0
    return cov / ((var_h * var_m) ** 0.5)


def pairwise_accuracy(human: Dict[str, float], model: Dict[str, float]) -> Tuple[float, int, float]:
    """
    Fraction of human-distinct candidate pairs ordered correctly by model.
    Returns (accuracy, num_pairs, correct_points) where a model tie
    on a human-distinct pair counts as 0.5.
    """
    keys = [k for k in human if k in model]
    total = 0
    correct = 0.0
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if human[a] == human[b]:
                continue
            total += 1
            higher_human = a if human[a] > human[b] else b
            lower_human = b if human[a] > human[b] else a
            if model[higher_human] > model[lower_human]:
                correct += 1.0
            elif model[higher_human] == model[lower_human]:
                correct += 0.5
    accuracy = (correct / total) if total else 0.0
    return accuracy, total, correct


def summarise_ranking(human: Dict[str, float], model: Dict[str, float]) -> Dict:
    """Full summary dict for one job: metrics + both rankings."""
    accuracy, pairs, correct = pairwise_accuracy(human, model)
    return {
        "human_scores": dict(human),
        "model_scores": {k: round(float(v), 4) for k, v in model.items()},
        "human_ranking": [k for k, _ in sorted(human.items(), key=lambda kv: (-kv[1], kv[0]))],
        "model_ranking": [k for k, _ in sorted(model.items(), key=lambda kv: (-kv[1], kv[0]))],
        "spearman_rho": round(spearman_correlation(human, model), 4),
        "pairwise_accuracy": round(accuracy, 4),
        "pairs_compared": pairs,
        "pairs_correct": correct,
    }


def aggregate(summaries: Iterable[Dict]) -> Dict:
    """Mean metrics across jobs (jobs with no comparable pairs excluded)."""
    summaries = list(summaries)
    rhos = [s["spearman_rho"] for s in summaries]
    accs = [s["pairwise_accuracy"] for s in summaries if s["pairs_compared"] > 0]
    return {
        "mean_spearman_rho": round(sum(rhos) / len(rhos), 4) if rhos else 0.0,
        "mean_pairwise_accuracy": round(sum(accs) / len(accs), 4) if accs else 0.0,
        "jobs_evaluated": len(summaries),
    }
