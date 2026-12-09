"""CareerMatch AI FastAPI service and static frontend."""
from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from pypdf import PdfReader

from backend import llm
from backend.matcher import has_sbert, match_jobs, priority_gaps, public_match, rank_by_text, simulate
from backend.skills import SKILLS, extract_skills

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
DEFAULT_MATCHING_ENGINE = os.getenv("MATCHING_ENGINE", "tfidf").strip().lower()
if DEFAULT_MATCHING_ENGINE not in {"tfidf", "lsi", "sbert"}:
    raise ValueError("MATCHING_ENGINE must be one of: tfidf, lsi, sbert")
app = FastAPI(title="CareerMatch AI", version="4.0.0", description="Explainable matching + generative AI interview coach")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")


class Job(BaseModel):
    id: str = Field(min_length=1, max_length=70)
    company: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=120)
    location: str = Field(default="Unspecified", max_length=120)
    description: str = Field(min_length=20, max_length=12000)


class BaseInput(BaseModel):
    resume_text: str = Field(min_length=30, max_length=50000)
    jobs: list[Job] | None = Field(default=None, min_length=1, max_length=100)
    engine: Literal["lsi", "sbert", "tfidf"] = DEFAULT_MATCHING_ENGINE

    @model_validator(mode="after")
    def unique_ids(self):
        if self.jobs and len({j.id for j in self.jobs}) != len(self.jobs):
            raise ValueError("Job IDs must be unique")
        return self


class SimulateInput(BaseInput):
    job_id: str
    added_skills: list[str] = Field(default_factory=list, max_length=25)


class MatchInput(BaseInput):
    rank_by: Literal["compatibility", "text"] = "compatibility"


class AIInput(BaseModel):
    resume_text: str = Field(min_length=30, max_length=50000)
    job: Job


class FeedbackInput(AIInput):
    question: str = Field(min_length=10, max_length=1500)
    answer: str = Field(min_length=15, max_length=5000)


def demo_jobs() -> list[dict]:
    with (DATA / "demo_jobs.csv").open(newline="", encoding="utf-8") as fp:
        return list(csv.DictReader(fp))

# new function to load the jobs from the database or the demo jobs
def load_jobs() -> list[dict]:

    source = os.getenv("JOB_DATA_SOURCE", "demo")

    if source == "demo":
        return demo_jobs()

    if source != "real":
        raise ValueError("Invalid JOB_DATA_SOURCE")

    path = DATA / "real_jobs.csv"

    if not path.exists():
        raise HTTPException(
            503,
            "Real job dataset has not been prepared."
        )

    with path.open(
        newline="", encoding="utf-8"
    ) as file:

        records = list(csv.DictReader(file))

    return [
        Job.model_validate(record).model_dump()
        for record in records
    ]

# modify the function to load the jobs from the database or the demo jobs
def jobs_as_dicts(jobs: list[Job] | None):
    if jobs:
        return [j.model_dump() for j in jobs]

    return load_jobs()

def compute(text: str, jobs: list[dict], engine: str):
    try:
        return match_jobs(text, jobs, engine)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.get("/")
def homepage():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "demo_jobs": len(demo_jobs()),
            "llm": llm.settings(),
            "methods": {"lsi": True, "tfidf": True, "sbert_installed": has_sbert()},
            "matching_engine": DEFAULT_MATCHING_ENGINE,
            "scoring": "The website ranks by text similarity. The what-if index uses 60% text similarity and 40% job skill coverage when available."}

# modify the function to load the jobs from the database or the demo jobs
@app.get("/api/jobs")
def jobs():

    source = os.getenv("JOB_DATA_SOURCE", "demo")

    return {
        "jobs": load_jobs(),
        "source": source,
        "note": (
            "Collected job postings; availability may change."
            if source == "real"
            else "Fictional demonstration job postings."
        )
    }

@app.get("/api/example-resume")
def example_resume():
    return {"resume_text": (DATA / "demo_resume.txt").read_text(encoding="utf-8"), "synthetic": True}


@app.post("/api/parse-resume")
async def parse_resume(file: UploadFile = File(...)):
    name = (file.filename or "").lower()
    if not name.endswith((".pdf", ".txt")):
        raise HTTPException(415, "Upload a text-based PDF or TXT file.")
    content = await file.read(3_000_001)
    await file.close()
    if len(content) > 3_000_000:
        raise HTTPException(413, "Maximum upload size is 3 MB.")
    try:
        if name.endswith(".pdf"):
            from io import BytesIO
            pdf = PdfReader(BytesIO(content))
            if len(pdf.pages) > 25:
                raise HTTPException(422, "PDF must have 25 pages or fewer.")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        else:
            text = content.decode("utf-8-sig")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, "Could not read this file. Try a text-based PDF or TXT.") from exc
    if len(text.strip()) < 30:
        raise HTTPException(422, "Not enough extractable text. Scanned/image-only PDFs require OCR (not included).")
    return {"resume_text": text[:50000], "characters": min(len(text), 50000), "truncated": len(text) > 50000}

# modify the function to load the jobs from the database or the demo jobs
# add the note to the function

@app.post("/api/match")
def match(payload: MatchInput):
    ranked, effective = compute(payload.resume_text, jobs_as_dicts(payload.jobs), payload.engine)
    if payload.rank_by == "text":
        ranked = rank_by_text(ranked)
    return {"engine_requested": payload.engine, "engine_used": effective,
            "ranked_by": payload.rank_by,
            "total_jobs": len(ranked), "resume_skills": sorted(extract_skills(payload.resume_text)),
            "recommendations": [public_match(m) for m in ranked[:5]],
            "priority_gaps": priority_gaps(ranked),
            "note": (
                "Scores are heuristic compatibility indices. "
                "Missing skills mean not evidenced in the resume."
            )
}


@app.post("/api/simulate")
def what_if(payload: SimulateInput):
    unknown = sorted(set(payload.added_skills) - set(SKILLS))
    if unknown:
        raise HTTPException(422, {"unknown_skills": unknown, "valid_skills": sorted(SKILLS)})
    ranked, effective = compute(payload.resume_text, jobs_as_dicts(payload.jobs), payload.engine)
    base = next((m for m in ranked if m.job_id == payload.job_id), None)
    if base is None:
        raise HTTPException(404, "Job ID not found in supplied dataset.")
    simulated = simulate(base, payload.added_skills)
    return {"engine_used": effective, "baseline": public_match(base),
            "simulated": public_match(simulated),
            "delta": round(simulated.score - base.score, 1),
            "assumed_skills": sorted(set(payload.added_skills) - base.resume_skills),
            "note": "Hypothetical only. Semantic similarity is held fixed. This is NOT a hiring probability or verified qualification."}



def llm_error(exc):
    if isinstance(exc, llm.LLMNotConfigured):
        return HTTPException(503, str(exc))
    return HTTPException(502, str(exc))


@app.post("/api/ai/interview/questions")
async def ai_questions(payload: AIInput):
    try:
        return await llm.interview_questions(payload.resume_text, payload.job.description, payload.job.title)
    except (llm.LLMNotConfigured, llm.LLMFailure) as exc:
        raise llm_error(exc) from exc


@app.post("/api/ai/interview/feedback")
async def ai_feedback(payload: FeedbackInput):
    try:
        return await llm.interview_feedback(payload.resume_text, payload.job.description, payload.job.title,
                                            payload.question, payload.answer)
    except (llm.LLMNotConfigured, llm.LLMFailure) as exc:
        raise llm_error(exc) from exc


@app.post("/api/ai/resume-suggestions")
async def ai_resume_suggestions(payload: AIInput):
    missing = sorted(extract_skills(payload.job.description) - extract_skills(payload.resume_text))
    try:
        return await llm.resume_suggestions(payload.resume_text, payload.job.description, payload.job.title, missing)
    except (llm.LLMNotConfigured, llm.LLMFailure) as exc:
        raise llm_error(exc) from exc
