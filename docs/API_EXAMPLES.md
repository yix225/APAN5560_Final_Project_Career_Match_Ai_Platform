# API examples (FastAPI + Swagger)

Open `http://localhost:8000/docs` for **interactive documentation** with example input boxes.

## Health check

```bash
curl http://localhost:8000/api/health
```

## Job list and synthetic resume

```bash
curl http://localhost:8000/api/jobs
curl http://localhost:8000/api/example-resume
```

## Match a pasted resume

```bash
curl -X POST http://localhost:8000/api/match \
  -H 'Content-Type: application/json' \
  -d '{"resume_text":"I have worked in business analysis with Python, Excel, SQL, project management, and stakeholder communication experience.","engine":"tfidf","rank_by":"text"}'
```

Returned JSON contains `recommendations` (top five), `resume_skills`, and `priority_gaps`. The website requests `rank_by="text"` and displays `text_score`. Existing API clients that omit `rank_by` get the 60/40 compatibility ordering using `score`. The optional `engine="sbert"` requires SBERT dependencies and weights.

## What-if simulation

```bash
curl -X POST http://localhost:8000/api/simulate \
  -H 'Content-Type: application/json' \
  -d '{"resume_text":"I have worked in business analysis with Python, Excel, SQL, project management, and stakeholder communication experience.","engine":"tfidf","job_id":"J01","added_skills":["Tableau"]}'
```

In `JOB_DATA_SOURCE=real` mode, replace `J01` with a job ID from your match response. Read `baseline`, `simulated`, and `delta`. The simulator is not changing the original text; it is holding the semantic component fixed and adding hypothetical evidence to the skill index.

## Generative interview coach

Configure an actual OpenAI-compatible provider first. Use your chosen job's complete JSON record from `/api/jobs`.

### Questions

`POST /api/ai/interview/questions`:

```json
{
  "resume_text": "I have worked in business analysis with Python, Excel, SQL, project management, and stakeholder communication experience.",
  "job": {
    "id":"my-job-1", "title":"Business Analyst", "company":"Example",
    "location":"Remote",
    "description":"Looking for a Business Analyst with SQL, Excel, stakeholder communication, Tableau and project management experience."
  }
}
```

### Answer evaluation

`POST /api/ai/interview/feedback` takes the same two fields plus:

```json
{
  "question": "How did you present a technical analysis to nontechnical stakeholders?",
  "answer": "I prepared a SQL-based analysis and used Excel charts to explain the results to the project team."
}
```

### Resume improvements

`POST /api/ai/resume-suggestions` takes the same two fields as the question endpoint.

Without an LLM provider, these three endpoints return `503` (configuration required). Model output is subject to human review.

## Separate model comparison

The three-method comparison is **not a public website/API feature in V4**. To run it, open `evaluation/model_comparison.ipynb` from the project root. Run `python -m scripts.evaluate` for fictional examples or `python -m scripts.evaluate_real` for the 20 labeled profiles and 80 collected postings.
