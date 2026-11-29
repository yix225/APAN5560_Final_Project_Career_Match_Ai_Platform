import csv
import json
from pathlib import Path

import pandas as pd

from backend.matcher import match_jobs
from scripts.evaluate import ranking_metrics

BASE = Path(__file__).resolve().parents[1]

METHODS = ["tfidf", "lsi", "sbert"]


def main():

    with open(
        BASE / "data" / "real_jobs.csv",
        encoding="utf-8"
    ) as file:
        jobs = list(csv.DictReader(file))

    with open(
        BASE / "data" / "real_evaluation_cases.json",
        encoding="utf-8"
    ) as file:
        cases = json.load(file)

    valid_ids = {job["id"] for job in jobs}

    for case in cases:
        relevant = set(case["relevant_job_ids"])

        if not relevant or not relevant <= valid_ids:
            raise ValueError(
                f"Invalid labels: {case['profile_id']}"
            )

    results = []
    failures = []

    for method in METHODS:

        for case in cases:

            try:

                ranked, actual_engine = match_jobs(
                    case["resume"],
                    jobs,
                    method
                )

                if actual_engine != method:
                    raise RuntimeError(
                        f"Unexpected engine: {actual_engine}"
                    )

                predicted_ids = [
                    job.job_id for job in ranked
                ]

                metrics = ranking_metrics(
                    predicted_ids,
                    set(case["relevant_job_ids"])
                )

                results.append({
                    "model": method,
                    "profile_id": case["profile_id"],
                    **metrics
                })

            except (RuntimeError, ValueError) as error:

                failures.append({
                    "model": method,
                    "profile_id": case["profile_id"],
                    "error": str(error)
                })

    output = BASE / "results"
    output.mkdir(exist_ok=True)

    pd.DataFrame(failures).to_csv(
        output / "evaluation_failures.csv",
        index=False
    )

    if not results:
        raise RuntimeError("No successful evaluations.")

    df = pd.DataFrame(results)

    df.to_csv(
        output / "real_model_details.csv",
        index=False
    )

    summary = df.groupby("model").agg(
        evaluated_profiles=("profile_id", "count"),
        precision_at_5=("precision_at_5", "mean"),
        recall_at_5=("recall_at_5", "mean"),
        ndcg_at_5=("ndcg_at_5", "mean")
    )

    summary["complete"] = (
        summary["evaluated_profiles"] == len(cases)
    )

    summary.to_csv(
        output / "real_model_metrics.csv"
    )

    print(summary)
    print("Failed evaluations:", len(failures))


if __name__ == "__main__":
    main()