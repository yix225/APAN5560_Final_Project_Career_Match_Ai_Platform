import asyncio
import json
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from backend.llm import (
    generate_json,
    interview_questions,
    interview_feedback,
    settings
)


BASE = Path(__file__).resolve().parents[1]


async def baseline_questions(title):

    return await generate_json(
        system=(
            "You are an interview coach. "
            "Generate exactly five interview questions. "
            'Return JSON: {"questions": '
            '[{"question": "..."}]}'
        ),
        user=f"Job title: {title}"
    )


async def main():

    cases = json.loads(
        (
            BASE / "data" / "coach_test_cases.json"
        ).read_text(encoding="utf-8")
    )

    results = []
    failures = []

    for case in cases:

        try:

            start = time.perf_counter()

            baseline = await baseline_questions(
                case["job_title"]
            )

            baseline_latency = time.perf_counter() - start

            start = time.perf_counter()

            personalized = await interview_questions(
                case["resume"],
                case["job_description"],
                case["job_title"]
            )

            personalized_latency = (
                time.perf_counter() - start
            )

            feedback = await interview_feedback(
                case["resume"],
                case["job_description"],
                case["job_title"],
                case["question"],
                case["answer"]
            )

            results.append({
                "case_id": case["case_id"],
                "model": settings()["model"],
                "baseline": baseline,
                "personalized": personalized,
                "feedback": feedback,
                "baseline_latency": baseline_latency,
                "personalized_latency": personalized_latency
            })

            print("Completed:", case["case_id"])

        except Exception as error:

            failures.append({
                "case_id": case["case_id"],
                "error": str(error)
            })

    output = BASE / "results"
    output.mkdir(exist_ok=True)

    (output / "coach_outputs.json").write_text(
        json.dumps(
            results,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    (output / "coach_failures.json").write_text(
        json.dumps(failures, indent=2),
        encoding="utf-8"
    )

    print("Completed cases:", len(results))
    print("Failed cases:", len(failures))


if __name__ == "__main__":
    asyncio.run(main())