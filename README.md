# CareerMatch AI

**Columbia University | APAN 5560 — Applied Generative AI | Fall 2026**  
Group 6: Xiyao Song, Yinuo Xu, Zexuan Yu

## Project Overview

CareerMatch AI is an educational prototype for explainable résumé-to-job matching and personalized interview preparation. Instead of providing only a match score, the platform identifies which job requirements are evidenced in a résumé, highlights skill gaps, and generates interview questions tailored to those gaps.

## Key Features

- **Resume & Jobs:** Upload a PDF or TXT résumé, or load the included sample résumé and job postings.
- **Job Matches:** Rank jobs and display a compatibility score, evidenced skills, and skill terms not found in the résumé.
- **What-if Simulator:** Estimate how adding a hypothetical skill would change the compatibility score.
- **AI Interview Coach:** Generate personalized interview questions, provide answer feedback, and suggest evidence-grounded résumé improvements using a configured language model.

## Data

The real-posting evaluation uses job descriptions collected through the public [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html) from Airbnb, Cloudflare, Databricks, Figma, and Stripe. The 369 raw postings were cleaned, deduplicated, and sampled to obtain 80 postings. The ranking evaluation uses 20 résumé-like profiles with supplied relevant-job labels. The origin and independent validation of these labels have not been established.

| File | Description |
| --- | --- |
| `data/raw_jobs.csv` | 369 raw job postings |
| `data/real_jobs.csv` | 80 cleaned and sampled postings |
| `data/real_evaluation_cases.json` | 20 labeled test profiles |
| `data/demo_jobs.csv`, `data/demo_resume.txt` | Fictional examples for product demonstration |
| `data/evaluation_cases.json` | Synthetic ranking evaluation cases |
| `data/coach_test_cases.json` | Interview coach evaluation cases |

## Methodology

The offline evaluation compares three text-matching methods:

- **TF-IDF:** Word and bigram similarity baseline.
- **LSI:** TF-IDF with truncated singular value decomposition (SVD).
- **Sentence-BERT (SBERT):** Pretrained `all-MiniLM-L6-v2` sentence embeddings.

The website defaults to SBERT. When recognizable job skills are present, the compatibility index combines 60% clipped cosine similarity and 40% explicit skill coverage. Otherwise, it uses text similarity alone. A dictionary-based skill extractor maps recognized terms and aliases to canonical skills. The what-if simulator holds text similarity fixed and recalculates skill coverage using hypothetical skills.

The score is a heuristic compatibility index, not a hiring probability. A skill that is not evidenced in a résumé does not necessarily indicate a lack of ability.

The generative AI component is separate from the deterministic matching process. It uses structured résumé, job, and skill-gap context to generate interview questions, answer feedback, and résumé suggestions. Gemini was used in the archived coach evaluation through an OpenAI-compatible interface.

## Evaluation Results

The real-posting benchmark measures Precision@5, Recall@5, and NDCG@5 against the supplied relevance labels for 20 profiles and 80 jobs.

| Model | Completed profiles | Precision@5 | Recall@5 | NDCG@5 (60/40) | NDCG@5 (text only) |
| --- | ---: | ---: | ---: | ---: | ---: |
| TF-IDF | 20/20 | 0.290 | 0.547 | 0.425 | 0.601 |
| LSI | 20/20 | 0.300 | 0.529 | 0.473 | 0.506 |
| SBERT | 0/20 | — | — | — | — |

Text-only TF-IDF achieved the highest recorded NDCG@5, while LSI performed better under the combined 60/40 score. Adding skill coverage reduced mean NDCG@5 for both completed methods. These results suggest that explicit skill coverage can support explanations without necessarily improving ranking. SBERT was demonstrated in the website, but its offline benchmark was incomplete because the required dependency was unavailable in the evaluation environment.

The archived Gemini evaluation includes two cases with baseline and personalized interview questions and answer-feedback examples. Independent human ratings have not been completed. The [QA notes](docs/SUBMISSION_QA.md) also record 18 passing automated tests in the documented test environment.

Saved evaluation evidence:

- [Ranking metrics](results/real_model_metrics.csv)
- [Per-profile results](results/real_model_details.csv)
- [Benchmark failures](results/evaluation_failures.csv)
- [Archived Gemini outputs](results/coach_outputs_archive_1796244538826551000.json)
- [Offline model comparison notebook](evaluation/model_comparison.ipynb)

## System Architecture

The application uses a FastAPI backend, an HTML/CSS/JavaScript frontend, and Docker. The matching and skill extraction modules run separately from the language model integration. Interactive API documentation is available at `/docs` when the service is running.

See [architecture](docs/ARCHITECTURE.md) and [API examples](docs/API_EXAMPLES.md) for implementation details.

## Start the Website (Docker)

1. Clone this repository and start Docker Desktop.
2. From the repository root, run:

   ```bash
   docker compose up --build
   ```

3. Open [http://localhost:8000](http://localhost:8000). API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).
4. Load the sample résumé, select **Find my matches**, and explore the match details and what-if simulator.

Windows users can also run `start_windows.bat`; macOS/Linux users can run `start_mac_linux.sh`.

The default mode uses fictional demo jobs. To use the 80 collected postings, copy `.env.example` to `.env`, set `JOB_DATA_SOURCE=real`, and restart the service. The first SBERT inference requires internet access to download pretrained model weights. If SBERT is unavailable, the application reports an error rather than silently substituting another model.

For an alternative that does not require SBERT weights, set `INSTALL_SBERT=0` and `MATCHING_ENGINE=lsi` in `.env` and rebuild. If port 8000 is occupied, set `APP_PORT` to another available port in `.env`.

To stop the service:

```bash
docker compose down
```

### Enable the AI Interview Coach

Copy `.env.example` to `.env` if it does not already exist. The matching and simulation features work without an LLM, but the coach and résumé suggestions require a configured provider.

For Gemini, configure the OpenAI-compatible interface using a valid Gemini API key, supported model identifier, and compatible base URL:

```ini
LLM_PROVIDER=openai
LLM_MODEL=<supported-gemini-model>
LLM_API_KEY=<your-api-key>
LLM_BASE_URL=<gemini-openai-compatible-base-url>
```

The same interface supports OpenAI, and a separate `ollama` provider option supports a compatible local model. See `.env.example` for configuration examples. Restart the Docker service after changing the environment. Keep actual API keys in the local `.env` file and never commit them to GitHub.

## Reproduce the Offline Evaluation

From the project root, install the Python dependencies:

```bash
python -m pip install -r requirements-dev.txt -r requirements-sbert.txt
```

Run the real-posting benchmark:

```bash
python -m scripts.evaluate_real --output-dir results/reproduction
```

This writes summary metrics, per-profile results, and failure records without overwriting the checked-in benchmark outputs. SBERT requires its pretrained weights; unavailable methods are reported as incomplete.

For the synthetic diagnostic benchmark, run `python -m scripts.evaluate`, or open `evaluation/model_comparison.ipynb` in Jupyter or VS Code after installing `notebook`, `pandas`, and `matplotlib`. The synthetic cases are for diagnostic testing and should not be interpreted as real-world accuracy evidence.

Run the automated tests with:

```bash
python -m pytest -q
```

## Repository Structure

| Path | Purpose |
| --- | --- |
| `backend/` | FastAPI service, résumé parsing, matching, skill extraction, and LLM integration |
| `static/` | Web interface |
| `data/` | Collected postings, demonstration data, and evaluation cases |
| `evaluation/` | Offline comparison notebook and human evaluation forms |
| `results/` | Saved ranking metrics, diagnostic outputs, and coach evaluation evidence |
| `scripts/` | Data collection, preparation, and evaluation scripts |
| `tests/` | Automated API and model tests |
| `docs/` | Supporting architecture, API, and QA documentation |
| `Dockerfile`, `compose.yaml`, `.env.example` | Deployment and configuration |

## Limitations and Future Work

- Complete the SBERT ranking benchmark and independently validate the relevance labels.
- Evaluate alternative scoring weights and distinguish résumé evidence from actual skills.
- Conduct human review of generated interview questions and answer feedback.
- Expand the evaluation corpus beyond the selected companies and job categories.
- Use fictional or anonymized résumés for demonstrations. A configured cloud LLM may receive submitted text; this educational prototype is not designed as a production hiring system.
