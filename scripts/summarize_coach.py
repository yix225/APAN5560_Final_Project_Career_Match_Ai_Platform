import argparse
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
DIMENSIONS = ["relevance", "personalization", "grounding", "actionability", "clarity"]


def summarize(df, source, partial=False):
    keys = ["case_id", "method", "reviewer"]
    required = DIMENSIONS + ["unsupported_claim"]
    if not set(keys + required).issubset(df.columns):
        raise ValueError("Missing required rating columns")
    df = df.copy()
    if df[keys].isna().any().any() or df.duplicated(keys).any():
        raise ValueError("Missing or duplicate rating identifiers")
    if not df.method.isin(["baseline", "personalized"]).all():
        raise ValueError("Unknown method")
    if source == "human" and df.reviewer.eq("LLM_JUDGE").any():
        raise ValueError("LLM ratings cannot be reported as human ratings")
    for col in required:
        df[col] = pd.to_numeric(df[col], errors="raise")
        allowed = [0, 1] if col == "unsupported_claim" else [1, 2, 3, 4, 5]
        if not df.loc[df[col].notna(), col].isin(allowed).all():
            raise ValueError(f"Invalid ratings in {col}")
    complete = df[required].notna().all(axis=1)
    print(f"Complete ratings: {complete.sum()}/{len(df)}")
    if not partial and not complete.all():
        raise ValueError("Ratings incomplete; fill them or use --partial for paired preliminary results")
    df = df.loc[complete].copy()
    counts = df.groupby(["case_id", "reviewer"])["method"].transform("nunique")
    if not partial and not counts.eq(2).all():
        raise ValueError("Unpaired rating records")
    df = df.loc[counts.eq(2)].copy()
    if df.empty:
        raise ValueError("No complete baseline/personalized rating pairs")
    df["overall_quality"] = df[DIMENSIONS].mean(axis=1)
    summary = df.groupby("method")[required + ["overall_quality"]].mean()
    summary["rating_count"] = df.groupby("method").size()
    summary["case_count"] = df.groupby("method").case_id.nunique()
    return summary.rename(columns={"unsupported_claim": "unsupported_claim_rating_rate"})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=["human", "llm"], default="human")
    p.add_argument("--partial", action="store_true")
    a = p.parse_args()
    df = pd.read_csv(BASE / "evaluation" / f"coach_{a.source}_ratings.csv")
    result = summarize(df, a.source, a.partial)
    out = BASE / "results" / f"coach_{a.source}{'_partial' if a.partial else ''}_metrics.csv"
    out.parent.mkdir(exist_ok=True)
    result.to_csv(out)
    print(result.round(3).to_string())
    print("Saved:", out)
