# this is the script to prepare the data for the model
# it will clean the data and save it to a new file
import pandas as pd
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

INPUT = BASE / "data" / "raw_jobs.csv"
OUTPUT = BASE / "data" / "real_jobs.csv"


def clean_text(text):

    text = str(text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def main():

    df = pd.read_csv(INPUT)

    print("Original records:", len(df))

    # 1. Remove missing essential information
    df = df.dropna(
        subset=["id", "title", "description"]
    ).copy()

    # 2. Fill missing metadata
    df["company"] = df["company"].fillna(
        "Unspecified"
    )

    df["location"] = df["location"].fillna(
        "Unspecified"
    )

    # 3. Normalize text
    for column in [
        "title", "company", "location", "description"
    ]:
        df[column] = df[column].apply(clean_text)

    # 4. Remove short or invalid descriptions
    df = df[df["description"].str.len() >= 100]

    # 5. Remove duplicated job postings
    df = df.drop_duplicates(subset=["id"])

    df = df.drop_duplicates(
        subset=["company", "title", "description"]
    )

    # 6. Match existing FastAPI validation limits
    df["id"] = df["id"].astype(str).str[:70]
    df["title"] = df["title"].str[:120]
    df["company"] = df["company"].str[:120]
    df["location"] = df["location"].str[:120]
    df["description"] = df["description"].str[:12000]

    # 7. Sample up to 80 jobs for the current MVP
    df = df.sample(
        n=min(80, len(df)),
        random_state=42
    )

    df = df.reset_index(drop=True)

    if df.empty:
        raise ValueError("No valid jobs after cleaning.")

    df.to_csv(OUTPUT, index=False)

    print("Cleaned records:", len(df))
    print("Saved to:", OUTPUT)


if __name__ == "__main__":
    main()