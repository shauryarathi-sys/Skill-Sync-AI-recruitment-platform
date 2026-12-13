"""
Evaluation runner: scores every (candidate x job) pair through the SAME
production functions used by the live app, then compares the resulting
rankings against the human labels in dataset.py.

Run inside the backend container:

    python -m app.eval.runner

Writes eval/results.json next to this file and prints a summary table.
First run downloads the embedding model (~90MB) if not already cached.
"""
import json
from pathlib import Path
from typing import Dict

from app.eval.dataset import CANDIDATES, HUMAN_LABELS, JOBS
from app.eval.metrics import aggregate, summarise_ranking
from app.services.match_scorer import (
    build_requirements,
    compute_cosine_similarity,
    compute_requirement_matches,
    compute_skill_gap,
    get_model,
    requirement_embedding_text,
    split_into_sentences,
)
from app.services.resume_parser import extract_skills_spacy


def score_pair(model, candidate: Dict, job: Dict) -> Dict:
    """Score one resume against one job using production logic."""
    resume_text = candidate["resume_text"]
    job_text = f"{job['title']}. {job['description']}. Required skills: {', '.join(job['required_skills'])}"

    skills = extract_skills_spacy(resume_text)
    resume_sentences = split_into_sentences(resume_text)
    requirements = build_requirements(job["description"], job["required_skills"])

    # Mirror production exactly: skills embed in context ("Experience with X")
    texts = (
        [resume_text, job_text]
        + resume_sentences
        + [requirement_embedding_text(r) for r in requirements]
    )
    embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)

    match_score = max(0.0, min(1.0, compute_cosine_similarity(embeddings[0], embeddings[1])))

    matches = compute_requirement_matches(
        resume_sentences=resume_sentences,
        requirements=requirements,
        resume_embeddings=embeddings[2:2 + len(resume_sentences)],
        requirement_embeddings=embeddings[2 + len(resume_sentences):],
        extracted_skills=skills,
        resume_text=resume_text,
    )
    matched = sum(1 for m in matches if m["status"] == "matched")

    return {
        "match_score": round(float(match_score), 4),
        "skill_gap": compute_skill_gap(job["required_skills"], skills),
        "extracted_skills": skills,
        "matched_requirements": matched,
        "total_requirements": len(matches),
    }


def main() -> Dict:
    model = get_model()
    names = {c["id"]: c["name"] for c in CANDIDATES}

    results: Dict = {"jobs": {}, "candidates": {}, "pair_scores": {}}
    summaries = []

    for job in JOBS:
        human = HUMAN_LABELS[job["id"]]
        model_scores: Dict[str, float] = {}

        for candidate in CANDIDATES:
            scored = score_pair(model, candidate, job)
            results["pair_scores"].setdefault(job["id"], {})[candidate["id"]] = scored
            model_scores[candidate["id"]] = scored["match_score"]

        summary = summarise_ranking(human, model_scores)
        results["jobs"][job["id"]] = summary
        summaries.append(summary)

        print()
        print(f"Job: {job['title']}")
        print(f"  {'candidate':<22} {'human':>6} {'model':>7}  model_rank")
        model_rank = {cid: i + 1 for i, cid in enumerate(summary["model_ranking"])}
        for cid, human_score in sorted(human.items(), key=lambda kv: (-kv[1], kv[0])):
            print(
                f"  {names.get(cid, cid):<22} {human_score:>6} "
                f"{summary['model_scores'][cid]:>7.4f}  #{model_rank[cid]}"
            )
        print(
            f"  Spearman rho = {summary['spearman_rho']} | "
            f"Pairwise accuracy = {summary['pairwise_accuracy']} "
            f"({summary['pairs_correct']}/{summary['pairs_compared']} pairs)"
        )

    results["aggregate"] = aggregate(summaries)
    results["candidates"] = names

    print()
    print("=" * 60)
    agg = results["aggregate"]
    print(f"Mean Spearman rho:        {agg['mean_spearman_rho']}")
    print(f"Mean pairwise accuracy:   {agg['mean_pairwise_accuracy']}")
    print(f"Jobs evaluated:           {agg['jobs_evaluated']}")
    print("=" * 60)

    out_path = Path(__file__).parent / "results.json"
    out_path.write_text(json.dumps(results, indent=2))
    print(f"\nFull results written to {out_path}")
    return results


if __name__ == "__main__":
    main()
