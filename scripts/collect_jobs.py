# this is the folder to grab the jobs from "Greenhouse " which provides a public job board endpoint that could returen the job info 
# endpoint return : job titles; descriptions; locations ; posting URl 
import csv
import html
import re
import time
from pathlib import Path

import httpx

BASE = Path(__file__).resolve().parents[1]
OUTPUT = BASE / "data" / "raw_jobs.csv"

# Example company board tokens.
# Verify which boards are currently available.
COMPANIES = {
    "Stripe": "stripe",
    "Databricks": "databricks",
    "Figma": "figma",
    "Cloudflare": "cloudflare",
    "Airbnb": "airbnb",
    "Ramp": "ramp"
}

KEYWORDS = [
    "data analyst",
    "data scientist",
    "data engineer",
    "software engineer",
    "business analyst",
    "product analyst",
    "machine learning",
    "analytics engineer",
    "business intelligence"
]


def clean_html(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def collect_company_jobs(company, board):

    url = (
        f"https://boards-api.greenhouse.io/"
        f"v1/boards/{board}/jobs"
    )

    response = httpx.get(
        url,
        params={"content": "true"},
        timeout=30
    )

    response.raise_for_status()

    records = []

    for job in response.json().get("jobs", []):

        title = job.get("title", "")

        if not any(
            keyword in title.lower()
            for keyword in KEYWORDS
        ):
            continue

        records.append({
            "id": f"GH-{board}-{job['id']}",
            "company": company,
            "title": title,
            "location": (
                job.get("location") or {}
            ).get("name", "Unspecified"),
            "description": clean_html(
                job.get("content", "")
            ),
            "source": "Greenhouse",
            "url": job.get("absolute_url", ""),
            "updated_at": job.get("updated_at", "")
        })

    return records


def main():

    all_jobs = []

    for company, board in COMPANIES.items():

        try:
            jobs = collect_company_jobs(company, board)
            all_jobs.extend(jobs)

            print(f"{company}: {len(jobs)} jobs")

        except httpx.HTTPError as error:
            print(f"{company}: {error}")

        time.sleep(1)

    if not all_jobs:
        raise RuntimeError("No jobs were collected.")

    OUTPUT.parent.mkdir(exist_ok=True)

    with OUTPUT.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(all_jobs[0].keys())
        )

        writer.writeheader()
        writer.writerows(all_jobs)

    print(f"Collected {len(all_jobs)} jobs")
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()