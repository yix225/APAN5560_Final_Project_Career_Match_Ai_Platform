# CareerMatch AI V4 — quick start for the team

This is a **prototype/code structure**, NOT a finished final project. The shipped resumes, JDs and evaluation labels are **fictional demos**. You need to integrate real, legitimately sourced data, test models, and verify Generative AI outputs before claiming real-world performance.

## Run website locally
1. Install Docker Desktop; start it.
2. Unzip, open the `CareerMatch_AI_Product_V4` folder in a terminal.
3. If a previous V3 server is running on port 8000, stop it in the **V3** folder: `docker compose down` (Ctrl+C first if attached).
4. Here in **V4**: `docker compose up --build`
5. Open **http://localhost:8000** (API docs **http://localhost:8000/docs**).
6. Click **Load sample resume** → **Find my matches** → try **What-if Simulator**.

Default matching engine is pretrained **SBERT**. First model use needs internet to download weights. If downloads fail, read `README.md` for the documented offline LSI option. The model selection and 3-method comparison are intentionally **not on the website**.

## For the offline model comparison
`evaluation/model_comparison.ipynb` compares TF-IDF, LSI/SVD, SBERT using the same examples. See `README.md` for local Python/Jupyter setup; it is separate from the Docker website and is for the final report.

## For the Generative AI features
Interview coach, answer feedback and resume tips use a **pretrained LLM via an API / Ollama**; no RNN/GAN is trained in this version. Without a configured LLM provider, those features do not generate results. Copy `.env.example` to `.env` for settings, use an appropriate key/model, and never commit secrets.

## Scope for final version
- Integrate the proposed Kaggle resume data + Hugging Face jobs data; check licensing and required fields.
- Create independent, manually labeled resume–JD relevance assessments to evaluate model rankings.
- Test real SBERT inference and real LLM-generated outputs with documented examples.
- Check skills and What-if behavior; document the limitations of heuristic match scores.
- Replace template results and team contributions with verified, real work.
