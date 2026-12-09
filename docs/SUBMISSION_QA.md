# CareerMatch AI submission QA

## Ranking benchmark

All three methods completed 20 profiles against 80 Greenhouse postings with zero failures. The benchmark uses repository-provided labels. No independent review of those labels is documented.

| Method | Profiles | Text P@5 | Text Recall@5 | Text NDCG@5 | 60/40 NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| TF-IDF | 20/20 | 0.330 | 0.588 | 0.601 | 0.425 |
| LSI | 20/20 | 0.290 | 0.551 | 0.506 | 0.473 |
| SBERT | 20/20 | 0.210 | 0.379 | 0.347 | 0.301 |

[Summary](../results/real_model_metrics.csv) · [Per-profile results](../results/real_model_details.csv) · [Failure CSV](../results/evaluation_failures.csv)

Text-only TF-IDF is the website default. The browser displays that ranking score and surfaces skill evidence separately. The what-if simulator uses the 60/40 index. Existing API callers can still use the compatibility ordering. Adding the 40% skill weight sometimes helped individual profiles. For LSI, R003 improved from 0.000 to 0.613 NDCG@5, while R020 fell from 1.000 to 0.571.

An exploratory weight sweep used the same job and résumé text similarities, exact dictionary coverage, score rounding, and tie-break as the main benchmark. Each weight assigns its complement to text similarity. Job descriptions with no detected skills use text similarity for any tested weight. TF-IDF reached 0.628 at 10% skill weight on the same labels. Treat this as an in-sample sensitivity result pending a held-out test.

| Skill weight | 0% | 10% | 20% | 30% | 40% | 50% | 60% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TF-IDF | 0.601 | 0.628 | 0.575 | 0.504 | 0.425 | 0.365 | 0.332 |
| LSI | 0.506 | 0.514 | 0.511 | 0.494 | 0.473 | 0.456 | 0.410 |
| SBERT | 0.347 | 0.366 | 0.370 | 0.330 | 0.301 | 0.253 | 0.266 |

The comparison ran on CPU using Python 3.12.16, scikit-learn 1.8.0, NumPy 2.3.5, pandas 2.2.3, PyTorch 2.6.0+cpu, sentence-transformers 3.4.1 and transformers 4.49.0. The SBERT model revision is pinned in [matcher.py](../backend/matcher.py). With its weights already on disk, the 80-posting SBERT run took 24.4 seconds for the first request, including model initialization and job encoding, and 0.014 seconds at the median for the remaining 19 requests with the same job corpus. These are local benchmark measurements.

## Generative interview coach

The [historical Gemini archive](../results/coach_outputs_archive_1796244538826551000.json) contains two runs with five questions per variant in each run. All 10 personalized questions contain grounding text and expected answer points. The title-only baseline did not request these fields. The archived C001 concerns data engineering and references Airflow and Spark. The archived C002 concerns Java backend engineering and references Redis. Both IDs now point to a Stripe Data Analyst role in the current test set. Exact archived inputs are unavailable and their outputs cannot be paired with the current labels. The inspection establishes the output format only.

The [current runner](../scripts/evaluate_coach.py) uses the same provider, prompt instructions, résumé and job description for both question variants. One variant also receives extracted matching and unevidenced skills. The evaluation fingerprint includes the protocol and case input. The current dataset contains 24 cases forming 12 strong-versus-weak answer pairs for feedback checks. Fresh provider outputs and independent ratings are pending. During the recorded run, no live Gemini credentials were available.

## Product checks

- Passed 19 automated tests with a cached SBERT model. The coach response schema is exercised with a mocked provider.
- Verified the browser against local Uvicorn for both the 12 fictional postings and the 80 collected postings. Tested TXT upload, sample résumé, five text-ranked matches, evidence display, skill simulation and the unconfigured-coach message. Verified the OpenAPI route.
- For the fictional Data Analyst match, text similarity was 40.9%. Adding Power BI raised the hypothetical index from 59.5 to 64.5 and left text similarity unchanged.
- Docker configuration was reviewed. A Docker image build and live Gemini calls remain unverified.

## Reproduction

Follow the [README](../README.md) for local startup. Use `python -m scripts.evaluate_real --output-dir results/reproduction` for the ranking experiment, and `python -m pytest -q` for the automated tests. Run `python -m scripts.evaluate_coach --limit 24` after configuring a provider. Review outputs with the independent rating forms before treating question or feedback quality as measured.
