import json
from pathlib import Path
import pandas as pd
from scripts.evaluate_coach import fingerprint

BASE = Path(__file__).resolve().parents[1]
cases = {c["case_id"]: c for c in json.loads((BASE / "data/coach_test_cases.json").read_text())}
outputs = json.loads((BASE / "results/coach_outputs.json").read_text())
rows = []
for output in outputs:
    case = cases[output["case_id"]]
    if output.get("case_hash") != fingerprint(case):
        raise ValueError("Stale coach output; regenerate before scoring")
    rows.append(dict(case_id=case["case_id"], pair_id=case["pair_id"], answer_variant=case["answer_variant"], overall_score=output["feedback"]["overall_score"]))
if not rows:
    raise ValueError("No coach outputs")
df = pd.DataFrame(rows)
pairs = df.pivot(index="pair_id", columns="answer_variant", values="overall_score").reindex(columns=["strong", "weak"]).dropna()
if pairs.empty:
    raise ValueError("No complete strong/weak pairs")
pairs["score_difference"] = pairs.strong - pairs.weak
pairs["correct_order"] = pairs.strong > pairs.weak
pairs.to_csv(BASE / "results/coach_pairwise_metrics.csv")
print(pairs.to_string())
print("Complete pairs:", len(pairs), "Pairwise accuracy:", pairs.correct_order.mean(), "Average difference:", pairs.score_difference.mean())
