import pandas as pd
import argparse 
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUTPUT = BASE / "results" / "coach_metrics.csv"


parser = argparse.ArgumentParser()

parser.add_argument(
    "--source",
    choices=["human", "llm"],
    default="human"
)

args = parser.parse_args()

filename = (
    "coach_human_ratings.csv"
    if args.source == "human"
    else "coach_llm_ratings.csv"
)

df = pd.read_csv(
    BASE / "evaluation" / filename
)

if df.empty:
    raise ValueError("No evaluation ratings available.")

print("Evaluation source:", args.source)
print("Total ratings:", len(df))

# 3. Define evaluation dimensions
dimensions = [
    "relevance",
    "personalization",
    "grounding",
    "actionability",
    "clarity"
]

required = dimensions + ["unsupported_claim"]
expected_columns = ["case_id", "method", "reviewer"] + required

# 4. Check required columns
missing_columns = [
    col for col in expected_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing CSV columns: {missing_columns}"
    )

# 5. Convert rating fields to numeric values
for column in required:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

# 6. Check completion status
completed = df[required].notna().all(axis=1)

print("Completed ratings:", completed.sum())
print("Incomplete ratings:", (~completed).sum())

if not completed.all():

    print("\nIncomplete cases:")

    print(
        df.loc[
            ~completed,
            ["case_id", "method", "reviewer"]
        ].to_string(index=False)
    )

    raise ValueError(
        "Human evaluation is incomplete. "
        "Fill in the missing ratings before summarizing."
    )

# 7. Validate rating ranges
if not df[dimensions].isin([1, 2, 3, 4, 5]).all().all():
    raise ValueError(
        "Human ratings must be integers from 1 to 5."
    )

if not df["unsupported_claim"].isin([0, 1]).all():
    raise ValueError(
        "unsupported_claim must be 0 or 1."
    )

# 8. Validate unique rating records
if df.duplicated(
    ["case_id", "method", "reviewer"]
).any():
    raise ValueError("Duplicate rating records found.")

# 9. Calculate overall quality
df["overall_quality"] = df[dimensions].mean(axis=1)

# 10. Compare baseline and personalized methods
summary = df.groupby("method")[
    dimensions + [
        "overall_quality",
        "unsupported_claim"
    ]
].mean()

summary["rating_count"] = df.groupby("method").size()

summary = summary.rename(
    columns={
        "unsupported_claim":
        "unsupported_claim_rating_rate"
    }
)

# 11. Save results
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

# summary.to_csv(OUTPUT)
summary.to_csv(
    output / f"coach_{args.source}_metrics.csv"
)

print("\n===== HUMAN EVALUATION RESULTS =====\n")
print(summary.round(3))

print("\nResults saved to:", OUTPUT)