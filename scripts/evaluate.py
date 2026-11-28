"""Synthetic demonstration evaluation: 5 FICTIONAL resumes x 12 FICTIONAL JDs.

Usage from repo root: python -m scripts.evaluate
NOT a real-world model benchmark. Every label is manually authored for the demo.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from backend.main import demo_jobs
from backend.matcher import match_jobs, simulate
from backend.skills import extract_skills

BASE = Path(__file__).resolve().parents[1]
METHODS = ("tfidf", "lsi", "sbert")
K = 5


def ranking_metrics(predicted_ids: list[str], relevant: set[str], k: int = K) -> dict:
    top = predicted_ids[:k]
    hits = len(set(top) & relevant)
    dcg = sum(1 / math.log2(i + 2) for i, job_id in enumerate(top) if job_id in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return {
        "precision_at_5": hits / k,
        "recall_at_5": hits / len(relevant) if relevant else 0.0,
        "ndcg_at_5": dcg / ideal if ideal else 0.0,
        "relevant_found_at_5": hits,
    }


def evaluate() -> dict:
    cases = json.loads((BASE / "data" / "evaluation_cases.json").read_text(encoding="utf-8"))
    jobs = demo_jobs()
    tp = fp = fn = 0
    for case in cases:
        gold, pred = set(case["gold_skills"]), extract_skills(case["resume"])
        tp += len(gold & pred)
        fp += len(pred - gold)
        fn += len(gold - pred)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    methods: dict = {}
    for method in METHODS:
        case_results = []
        actual_used = set()
        checks_ok = checks_total = 0
        try:
            for case in cases:
                ranked, effective = match_jobs(case["resume"], jobs, method)
                actual_used.add(effective)
                ids = [x.job_id for x in ranked]
                metrics = ranking_metrics(ids, set(case["relevant_job_ids"]))
                for job in ranked:
                    checks_total += 1
                    if simulate(job, []).score == job.score:
                        checks_ok += 1
                    for gap in job.unevidenced_skills:
                        checks_total += 1
                        sim = simulate(job, [gap])
                        if sim.score >= job.score and gap not in sim.unevidenced_skills:
                            checks_ok += 1
                case_results.append({"profile_id": case["profile_id"],
                                     "top5_ids": ids[:K], **metrics})
            methods[method] = {
                "available": True,
                "engine_used": sorted(actual_used),
                "mean_precision_at_5": round(sum(x["precision_at_5"] for x in case_results) / len(case_results), 4),
                "mean_recall_at_5": round(sum(x["recall_at_5"] for x in case_results) / len(case_results), 4),
                "mean_ndcg_at_5": round(sum(x["ndcg_at_5"] for x in case_results) / len(case_results), 4),
                "what_if_checks": f"{checks_ok}/{checks_total}",
                "profiles": case_results,
            }
        except (ValueError, RuntimeError) as exc:
            methods[method] = {"available": False, "error": str(exc)}
    return {
        "dataset": {"resume_count": len(cases), "job_count": len(jobs), "label_source": "manually authored fictional examples"},
        "warning": "Illustrative synthetic diagnostic only (5 fictional resumes, 12 fictional JDs). Not representative of real users, real hiring performance, or statistical significance. All three algorithms share the same heuristic skill component.",
        "metrics_note": "P@5 = relevant results in top 5 / 5; Recall@5 = relevant results in top 5 / total relevant; NDCG@5 rewards earlier placement of relevant jobs. Relevance judgments are manually authored.",
        "skills": {"micro_precision": round(precision, 4), "micro_recall": round(recall, 4), "micro_f1": round(f1, 4)},
        "engines": methods,
    }


if __name__ == "__main__":
    result = evaluate()
    (BASE / "results").mkdir(exist_ok=True)
    outfile = BASE / "results" / "synthetic_evaluation_v4.json"
    outfile.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("Saved:", outfile)
