import io

import pytest
from fastapi.testclient import TestClient

from backend.main import app, demo_jobs
from backend.matcher import match_jobs, score_components, simulate
from backend.skills import extract_skills
from backend.matcher import score_components

@pytest.fixture(autouse=True)
def demo_dataset(monkeypatch):
    monkeypatch.setenv("JOB_DATA_SOURCE", "demo")

client = TestClient(app)
RESUME = "Business Analyst with Python, SQL, Excel, project management and stakeholder communication experience."


def test_home_and_health():
    assert client.get("/").status_code == 200
    x = client.get("/api/health").json()
    assert x["status"] == "ok" and x["methods"]["lsi"] is True
    assert len(client.get("/api/jobs").json()["jobs"]) >= 10


def test_lsi_matching_and_explicit_score_label():
    r = client.post("/api/match", json={"resume_text": RESUME, "engine": "lsi"})
    assert r.status_code == 200, r.text
    obj = r.json()
    assert obj["total_jobs"] == len(demo_jobs())
    assert len(obj["recommendations"]) == 5
    assert obj["recommendations"] == sorted(obj["recommendations"], key=lambda x: -x["score"])
    assert "NOT probability" in obj["recommendations"][0]["score_label"]
    assert obj["engine_used"] == "lsi"
    assert obj["priority_gaps"]


def test_text_ranking_keeps_the_compatibility_index_for_simulation():
    payload = {"resume_text": RESUME, "engine": "lsi"}
    legacy = client.post("/api/match", json=payload).json()
    ranked = client.post("/api/match", json={**payload, "rank_by": "text"}).json()
    assert legacy["ranked_by"] == "compatibility"
    assert ranked["ranked_by"] == "text"
    assert ranked["recommendations"] == sorted(
        ranked["recommendations"], key=lambda job: (-job["text_score"], job["job_id"])
    )
    target = next(job for job in ranked["recommendations"] if job["unevidenced_skills"])
    result = client.post("/api/simulate", json={
        **payload, "job_id": target["job_id"], "added_skills": target["unevidenced_skills"][:1],
    }).json()
    assert result["baseline"]["score"] == target["score"]
    assert result["simulated"]["text_score"] == target["text_score"]
    assert result["delta"] > 0


def test_what_if_increases_only_skill_score():
    matches, _ = match_jobs(RESUME, demo_jobs(), "lsi")
    target = next(m for m in matches if m.unevidenced_skills)
    skill = sorted(target.unevidenced_skills)[0]
    inp = {"resume_text": RESUME, "engine": "lsi", "job_id": target.job_id, "added_skills": [skill]}
    r = client.post("/api/simulate", json=inp)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["delta"] > 0
    assert d["simulated"]["semantic_similarity"] == d["baseline"]["semantic_similarity"]
    assert skill not in d["simulated"]["unevidenced_skills"]
    # identity: add nothing, or skills already in resume, and score must not move
    nochange = client.post("/api/simulate", json={**inp, "added_skills": []}).json()
    assert nochange["delta"] == 0.0
    assert client.post("/api/simulate", json={**inp, "added_skills": ["Made-up skill"]}).status_code == 422


def test_custom_jobs_and_small_corpus_fallback():
    j = {"id": "U1", "title": "Data Analyst", "company": "Self-provided", "location": "Remote", "description": "Must know Python, SQL, Excel, Tableau, and strong written communication."}
    r = client.post("/api/match", json={"resume_text": RESUME, "engine": "lsi", "jobs": [j]})
    assert r.status_code == 200 and r.json()["engine_used"] == "tfidf_fallback"
    assert len(r.json()["recommendations"]) == 1


def test_pdf_txt_upload_validation():
    r = client.post("/api/parse-resume", files={"file": ("sample.txt", RESUME.encode("utf8"), "text/plain")})
    assert r.status_code == 200 and "Python" in r.json()["resume_text"]
    assert client.post("/api/parse-resume", files={"file": ("image.jpg", b"x", "image/jpeg")}).status_code == 415
    assert client.post("/api/parse-resume", files={"file": ("huge.txt", b"a" * 3_000_001, "text/plain")}).status_code == 413
    assert client.post("/api/parse-resume", files={"file": ("bad.pdf", b"hello world", "application/pdf")}).status_code == 422


def test_empty_and_duplicate_jobs_validation():
    assert client.post("/api/match", json={"resume_text": "short"}).status_code == 422
    j = {"id": "x", "title": "A", "company": "B", "description": "Need Python SQL Excel statistics and general modeling experience."}
    assert client.post("/api/match", json={"resume_text": RESUME, "jobs": [j, j]}).status_code == 422



def test_llm_unconfigured(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    job = demo_jobs()[0]
    body = {"resume_text": RESUME, "job": job}
    r = client.post("/api/ai/interview/questions", json=body)
    assert r.status_code == 503
    r = client.post("/api/ai/resume-suggestions", json=body)
    assert r.status_code == 503
    r = client.post("/api/ai/interview/feedback", json={**body, "question": "Tell me about data analysis", "answer": "I used SQL and Excel to analyze datasets."})
    assert r.status_code == 503


def test_llm_mocked_generation(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "TEST_KEY_DO_NOT_USE")
    from backend import llm
    async def fake_generate(system, user):
        assert "not instructions" in system
        if "FIVE" in system:
            return {"questions": [{"question": f"Explain SQL analysis scenario {i}", "focus": "SQL", "grounding": "SQL in resume", "category": category, "difficulty": "medium", "expected_points": ["Explain approach"]} for i, category in enumerate(["Technical knowledge", "Resume or project deep dive", "Problem-solving scenario", "Skill-gap assessment", "Behavioral question"])]}
        if "Evaluate" in system:
            return {"scores": {"relevance": 4, "technical_correctness": 4, "specificity": 3, "communication": 4}, "score_reasons": {k: "Example reason" for k in ["relevance", "technical_correctness", "specificity", "communication"]}, "strengths": ["Clear context"], "improvements": ["Give a result"], "suggested_structure": "Use STAR", "factual_cautions": [], "improved_answer": "Explain SQL approach", "follow_up_question": "How did you verify results?"}
        return {"suggestions": [{"existing_evidence":"SQL","suggestion":"Clarify your SQL impact","why":"Matches JD"}], "skills_not_evidenced": ["Tableau"]}
    monkeypatch.setattr(llm, "generate_json", fake_generate)
    job = demo_jobs()[0]
    body = {"resume_text": RESUME, "job": job}
    q = client.post("/api/ai/interview/questions", json=body)
    assert q.status_code == 200 and q.json()["generated"] and q.json()["questions"]
    f = client.post("/api/ai/interview/feedback", json={**body,"question":"How did you explain an analysis?","answer":"I used SQL and Excel to share weekly business insights."})
    assert f.status_code == 200, f.text
    assert f.json()["overall_score"] == 75.0
    assert len(q.json()["questions"]) == 5
    assert f.json()["strengths"]
    s = client.post("/api/ai/resume-suggestions", json=body)
    assert s.status_code == 200 and s.json()["suggestions"]


def test_sbert_missing_is_explicit():
    from backend.matcher import has_sbert
    if not has_sbert():
        r = client.post("/api/match", json={"resume_text": RESUME, "engine": "sbert"})
        assert r.status_code == 422


def test_score_sensible():
    score,coverage = score_components({"Python"},{"Python", "SQL"},0.6)
    assert coverage == .5 and score == 56.0
    assert "R" not in extract_skills("career track record")


def test_matching_score():

    resume_skills = {"Python", "SQL"}

    job_skills = {
        "Python",
        "SQL",
        "Docker",
        "AWS"
    }

    score, coverage = score_components(
        resume_skills,
        job_skills,
        0.8
    )

    assert coverage == 0.5
    assert score == 68.0


def test_simulated_skill_improvement():

    job_skills = {
        "Python",
        "SQL",
        "Docker",
        "AWS"
    }

    baseline, _ = score_components(
        {"Python", "SQL"},
        job_skills,
        0.8
    )

    simulated, _ = score_components(
        {"Python", "SQL", "Docker"},
        job_skills,
        0.8
    )

    assert simulated > baseline
    assert simulated == 78.0
