"""V4 offline evaluation: no model comparison route in the website."""
import math
from fastapi.testclient import TestClient
from backend.main import app, demo_jobs
from backend.matcher import match_jobs
from scripts.evaluate import ranking_metrics

CLIENT = TestClient(app)
RESUME = "Business Analyst using Python, SQL, Excel, dashboard design and project management with stakeholder communication."



def test_ranking_metrics_binary_relevance():
    m=ranking_metrics(["a","b","c","d","e"],{"a","c"})
    assert math.isclose(m["precision_at_5"],0.4)
    assert math.isclose(m["recall_at_5"],1.0)
    assert 0 < m["ndcg_at_5"] < 1
    assert ranking_metrics(["a"], set())["ndcg_at_5"] == 0



def test_legacy_match_still_supports_all_baselines():
    for engine in ("tfidf","lsi"):
        matches,actual=match_jobs(RESUME,demo_jobs(),engine)
        assert len(matches)==len(demo_jobs())
        assert actual==engine
        assert matches[0].score>=matches[-1].score


def test_comparison_is_offline_only():
    assert CLIENT.post("/api/compare", json={"resume_text": RESUME}).status_code == 404
    assert CLIENT.get("/api/evaluate-demo").status_code == 404
    from scripts.evaluate import evaluate
    report = evaluate()
    assert set(report["engines"]) == {"tfidf", "lsi", "sbert"}
    assert report["dataset"]["resume_count"] == 5

def test_frontend_no_experiment_tab_or_engine_selector():
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    html=(root/"static/index.html").read_text()
    js=(root/"static/app.js").read_text()
    assert 'data-tab="comparison"' not in html
    assert 'id="engine"' not in html
    assert 'id="run-eval"' not in html
    assert '$("engine")' not in js
    assert 'runComparison' not in js
    assert 'matching_engine' in js
