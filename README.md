# CareerMatch AI — V4 (product site + separate model experiment)

APAN 5560 educational prototype · **FastAPI + HTML/CSS/JS + Docker** · no Streamlit.

## What changed from V3
- The **website has four pages**: Resume & Jobs, Job Matches, What-if Simulator, AI Interview Coach (plus resume suggestions).
- **No Compare 3 Models tab** and **no algorithm selector** in the browser. The product defaults to **Sentence-BERT**.
- TF-IDF / LSI(SVD) / SBERT comparison now lives in **`evaluation/model_comparison.ipynb`**, with Precision@5, Recall@5 and NDCG@5. This is an offline researcher workflow, **not the site**.
- V3's `/api/compare` and `/api/evaluate-demo` endpoints have been removed. Individual `/api/match`, `/api/simulate` and AI endpoints remain.
- V4 uses **port 8000 by default**. Stop V3 (or any other process using port 8000) before launching it.

## Start the website (Docker)
1. Unzip **V4 in a new folder**; do **not** paste V4 files into the V3 folder. If V3 is running, stop it from the V3 folder with `docker compose down` before launching V4 on the same port.
2. Ensure Docker Desktop is installed and running.
3. In the V4 folder, run `docker compose up --build`. Or double-click `start_windows.bat`.
4. Open **http://localhost:8000**. Interactive API docs: **http://localhost:8000/docs**.
5. Click **Load sample resume → Find my matches**, select a matched job, then test What-if Simulator.

**Important for SBERT:** Docker default `INSTALL_SBERT=1`; first SBERT inference downloads `sentence-transformers/all-MiniLM-L6-v2` weights from Hugging Face and needs internet. We cannot guarantee the local Docker/model download will work until you test it. If SBERT is unavailable, matching returns an **explicit error**, not fake/fallback SBERT results.

### Smaller offline variant
Copy `.env.example` to `.env` and set both `INSTALL_SBERT=0` and `MATCHING_ENGINE=lsi`, then rebuild with `docker compose up --build`. This makes the website use LSI (and requires no SBERT weights). It does **not** change the offline comparison notebook, which can still test TF-IDF and LSI.

`APP_PORT=8000` is the V4 default. You can change it in `.env` if desired. To stop the service press Ctrl+C and run `docker compose down` from the **same V4 folder**. V3 and V4 are separate Compose projects; they cannot both bind host port 8000 at the same time.

## Offline three-method evaluation — not on the website
The experiment notebook is **`evaluation/model_comparison.ipynb`**. Open it from the project root with Jupyter or VS Code Notebook. It imports shared code from `backend/matcher.py`; no Docker server, API key, or browser is required for this notebook.

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-sbert.txt
python -m pip install notebook pandas matplotlib
python -m notebook
```

Then open `evaluation/model_comparison.ipynb` and Run All. The first real SBERT run may need to download weights. If not installed/available, the notebook explicitly marks SBERT unavailable while still evaluating TF-IDF and LSI. It exports CSV/JSON to `results/`.

Alternative command-line comparison (no Jupyter required):

```bash
python -m scripts.evaluate
```

**Dataset caution:** The included 5 labeled resumes and 12 job descriptions are **fictional examples** with hand-authored labels, useful only to check code and explain metrics. They cannot support a real accuracy claim. Replace with properly sourced/authorized data and independently judged relevance labels for the final report. Comparison should focus on rankings and NDCG/Recall/P@5, **not raw percentages** that are not calibrated across models.

## Enable generative AI features
By default, the interview coach and resume suggestions will report that no LLM is configured. They do **not** return fake GPT answers. Copy `.env.example` to `.env` and fill one provider: e.g., `LLM_PROVIDER=openai`, `LLM_MODEL=<supported model>`, `LLM_API_KEY=<secret>`, `LLM_BASE_URL=https://api.openai.com/v1` (possibly paid); or `LLM_PROVIDER=ollama` with an accessible local model. Restart Docker afterwards. Do **not** put API keys in source files or GitHub. Model-generated information still needs human review.

## How matching and simulation work
Matching ranks jobs with a **60% clipped text similarity + 40% explicit skill coverage** heuristic when recognizable JD skills exist. It is a compatibility **index**, **not a hiring probability**. A missing skill means **not evidenced in the resume text**, not that the candidate lacks it. The what-if tool adds hypothetical recognized skills to the skill-coverage portion and keeps text similarity fixed.

## Project structure
- `static/` — four-page plain web UI
- `backend/` — FastAPI, PDF/TXT parser, TF-IDF/LSI/SBERT algorithms, generative LLM integration
- `evaluation/model_comparison.ipynb` — **three-model experiment (offline)**
- `scripts/evaluate.py` — runnable synthetic evaluation
- `data/` — fictional sample jobs, demo resume, manually authored evaluation labels
- `tests/` — API and model tests (`python -m pytest -q` after installing `requirements-dev.txt`)
- `docs/` — architecture, report/slide templates and API examples
- `compose.yaml`, `Dockerfile`, `.env.example` — Docker and model configuration

## What your group must verify before submission
1. Run an actual Docker build and real SBERT inference on your machine; the authoring environment lacks pretrained SBERT weights and Docker.
2. Test LLM interview question and feedback with a configured provider, check for unsupported claims.
3. Replace/improve fictional demo relevance labels with legitimate evaluation data.
4. Review scores and scientific limitations; report actual group contributions.
5. Keep sensitive personal resume data private; cloud LLM usage sends provided text to the vendor. No auth or persistent storage is implemented for deployment.
