# V4 — Suggested three-person handoff

You now have a working **starting codebase**, not a verified final submission. Each teammate should understand and genuinely contribute to the project before the group describes their work in the report.

| Focus | Suggested responsibilities | Deliverable you can verify |
|---|---|---|
| **Data & skills** | Find an appropriate source, document cleaning, improve resume/JD term normalization and check false skill matches | Dataset/cleaning notes and a sample manual skill audit |
| **Model comparison & evaluation** | Run `evaluation/model_comparison.ipynb` for TF-IDF/LSI/SBERT on labeled pairs, check rank differences, evaluate P@5/Recall@5/NDCG@5, discuss validity | Reproducible evaluation JSON/CSV and experiment notes |
| **API, Docker, generative UX** | Test the web frontend and Docker on one laptop; configure the actual LLM; collect rubric-based evidence on interview question quality | Real live-model screenshots/logs and human scoring sheet |

These workstreams are suggestions, **not** an attribution of work already completed.

## First 45-minute meeting

1. Download V4, install Docker Desktop, run `docker compose up --build` and load the fictional resume at http://localhost:8000.
2. Open `evaluation/model_comparison.ipynb` separately (outside the website). Verify SBERT model weights are available on the evaluator’s computer; never substitute a fake result.
3. Select a job under **Job Matches**, add a hypothetical skill in the simulator, then describe why only skill coverage changes.
4. Configure one LLM API or local Ollama for the **Interview Coach**; use fictional resume content for initial testing.
5. Assign independent labeled evaluation work. Do not write a claim of "SBERT beats TF-IDF" based on incomparable score magnitudes.
6. Record each teammate's real contributions in GitHub commits or issue notes.

## Final checklist

- [ ] Docker image builds, website works, and SBERT completes an **actual** inference on a teammate's machine.
- [ ] Same resume/JDs compared across all three methods; any fallback is reported.
- [ ] Evaluation labels and independent test data are documented. Precision@5 / Recall@5 / NDCG@5 actually calculated.
- [ ] One real generative question and feedback returned; manually checked for invented credentials or unsupported claims.
- [ ] The project report follows the 5 requested sections and clearly states each member's **actual** contribution.
- [ ] 3 slides / 3 minutes, with readable screenshot and realistic timing.
- [ ] `.env` and API keys are excluded from GitHub.
