"""Evaluate all labeled profiles against the collected job descriptions."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import pandas as pd

from backend.matcher import match_jobs, rank_by_text
from scripts.evaluate import ranking_metrics

BASE = Path(__file__).resolve().parents[1]
METHODS = ("tfidf", "lsi", "sbert")
DETAIL_COLUMNS = [
    "model", "profile_id", "precision_at_5", "recall_at_5", "ndcg_at_5",
    "relevant_found_at_5", "text_only_precision_at_5", "text_only_recall_at_5",
    "text_only_ndcg_at_5", "skill_coverage_ndcg_delta",
]


def evaluate_real(jobs: list[dict], cases: list[dict]):
    job_ids = {job["id"] for job in jobs}
    profile_ids = {case["profile_id"] for case in cases}
    if not jobs or len(job_ids) != len(jobs):
        raise ValueError("Evaluation requires a nonempty job corpus with unique IDs.")
    if not cases or len(profile_ids) != len(cases):
        raise ValueError("Evaluation requires a nonempty set of profiles with unique IDs.")

    for case in cases:
        relevant = set(case["relevant_job_ids"])
        if not relevant or not relevant <= job_ids:
            raise ValueError(f"Invalid relevance labels for {case['profile_id']}.")

    details = []
    failures = []
    for method in METHODS:
        for case in cases:
            row = {"model": method, "profile_id": case["profile_id"]}
            try:
                ranked, actual_engine = match_jobs(case["resume"], jobs, method)
                if actual_engine != method:
                    raise RuntimeError(f"Requested {method}, received {actual_engine}.")
            except (RuntimeError, ValueError) as exc:
                failures.append({**row, "error": str(exc)})
                continue

            relevant = set(case["relevant_job_ids"])
            metrics = ranking_metrics([job.job_id for job in ranked], relevant)
            text_metrics = ranking_metrics(
                [job.job_id for job in rank_by_text(ranked)], relevant
            )
            details.append({
                **row,
                **metrics,
                "text_only_precision_at_5": text_metrics["precision_at_5"],
                "text_only_recall_at_5": text_metrics["recall_at_5"],
                "text_only_ndcg_at_5": text_metrics["ndcg_at_5"],
                "skill_coverage_ndcg_delta": metrics["ndcg_at_5"] - text_metrics["ndcg_at_5"],
            })

    detail = pd.DataFrame(details, columns=DETAIL_COLUMNS)
    failure = pd.DataFrame(failures, columns=["model", "profile_id", "error"])
    metric_columns = [
        "precision_at_5", "recall_at_5", "ndcg_at_5",
        "text_only_precision_at_5", "text_only_recall_at_5",
        "text_only_ndcg_at_5", "skill_coverage_ndcg_delta",
    ]
    summary = detail.groupby("model")[metric_columns].mean().reindex(METHODS)
    evaluated = detail.groupby("model").size().reindex(METHODS, fill_value=0)
    summary.insert(0, "expected_profiles", len(cases))
    summary.insert(0, "evaluated_profiles", evaluated)
    summary["complete"] = summary["evaluated_profiles"] == summary["expected_profiles"]
    return summary, detail, failure


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "results")
    args = parser.parse_args()

    with (BASE / "data" / "real_jobs.csv").open(newline="", encoding="utf-8") as file:
        jobs = list(csv.DictReader(file))
    cases = json.loads((BASE / "data" / "real_evaluation_cases.json").read_text(encoding="utf-8"))
    summary, detail, failure = evaluate_real(jobs, cases)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.output_dir / "real_model_metrics.csv", float_format="%.6f")
    detail.to_csv(args.output_dir / "real_model_details.csv", index=False, float_format="%.6f")
    failure.to_csv(args.output_dir / "evaluation_failures.csv", index=False)

    print(f"{len(cases)} labeled profiles × {len(jobs)} collected jobs")
    print(summary.to_string())
    print(f"Failed evaluations: {len(failure)}")
    if not failure.empty:
        for method, rows in failure.groupby("model"):
            print(f"{method}: {rows.iloc[0]['error']}")
    return 0 if summary["complete"].all() else 1


if __name__ == "__main__":
    raise SystemExit(main())
