# Technical architecture and design choices

## Overview

```text
[Browser: plain HTML/CSS/JS]
  |                     +-----------------------+
  |  /api/parse-resume  | Text PDF/TXT parser   |
  |  /api/match         | dictionary skills     |
  +-------------------->| TF-IDF matrix + SVD   | -> Top 5 + evidence + gaps
  |                     | optional SBERT        |
  |  /api/simulate      | fixed semantic score  | -> hypothetical delta
  +-------------------->| recomputed coverage   |
  |                     +-----------------------+
  |
  |  /api/ai/interview/questions
  |  /api/ai/interview/feedback      +----------------------------+
  +-------------------------------->| OpenAI-compatible Chat API |
  |  /api/ai/resume-suggestions      | OpenAI OR local Ollama     |
  +-------------------------------->| Return structured JSON     |
                                    +----------------------------+
```

### Matching is **not** generative

- **TF-IDF baseline** represents lexical counts/weights.
- **LSI (Latent Semantic Indexing)** uses a TF-IDF matrix and **truncated singular value decomposition** into latent dimensions; cosine similarity compares resume and JD in that learned space.
- **SBERT** optionally encodes each document with pretrained sentence embeddings; cosine similarity compares the vectors.
- **Skill dictionary** maps known aliases to canonical skill labels. A resume phrase is explicit evidence of a *mention* only.
- **Browser ranking** sorts by TF-IDF text similarity by default. Skill evidence is presented with each match to explain the role's recognized requirements.
- **Compatibility index** combines clipped text similarity (weight `0.6`) and JD skill coverage (`0.4`). The simulator uses this index to model a hypothetical skill change.
- **What-if**: when assuming an additional recognized skill, recompute skill coverage while holding semantic similarity constant. This isolates the *assumed skill evidence* and ensures stability. It does not modify the real resume or claim the candidate learned the skill.

### Generative functionality

1. **Interview question generation**: a chat LLM takes verified context from candidate resume + target JD and generates targeted questions.
2. **Interview answer feedback**: a chat LLM takes one generated question, user's answer, resume, and JD and returns constructive suggestions.
3. **Resume improvement recommendations**: a chat LLM returns improvements grounded in content found in the user's text, without inventing skills or metrics.

OpenAI and local Ollama can be used via their compatible chat completions API. JSON structure is checked in code; **factual accuracy is not proven by structural validation**, so manual annotation is needed. Candidate/JD text is explicitly marked as untrusted data inside prompts.

## API design

The frontend makes JSON requests through FastAPI. The core code has no Streamlit dependency. `main.py` handles validation; `matcher.py` handles deterministic scoring; `llm.py` handles optional provider calls. Input length and file size are limited. The static UI uses escaped strings when rendering API data.

## Evaluation suggestions for the class

1. Use separately labeled resume-to-job pairs and calculate NDCG@5, Recall@5, Precision@5. Compare TF-IDF, LSI and optionally SBERT; do not rely only on synthetic records.
2. For skill extraction, manually label explicit resume skill mentions and compute precision, recall and F1. Audit false positives like negated mentions or synonyms.
3. For interview questions, ask independent raters to score relevance to JD, personalization to resume, and unsupported-claim rate. Document sample size and rating rubric.
4. For interview feedback, test answers with intentionally incomplete evidence and measure whether the model invents facts, suggests appropriate follow-up and gives actionable revisions.
5. For what-if, assert monotonicity, zero-delta when adding a skill already counted, stable semantic component and transparent formula.

The included `scripts/evaluate.py` covers parts of (1), (2) and (5) on **fictional examples only**.

## Reasonable next improvements

- Use more representative permitted resume/JD texts and standardize skill ontology with ESCO after checking access/API requirements.
- Replace dictionary-only extraction with contextual extraction using a model plus evidence spans; evaluate carefully.
- Add explicit rubric for required versus preferred qualifications; currently each recognized JD skill contributes equally.
- For multilingual resumes and PDFs with images, add reviewed OCR and language handling.
- Require a privacy policy, opt-in before sending resumes to external providers, authentication and rate-limits before any external deployment.

## V4: product UI versus offline evaluation

The website exposes Resume & Jobs, Job Matches, What-if Simulator and AI Interview Coach. The default `MATCHING_ENGINE=tfidf` can be set to `lsi` or `sbert` at launch. The optional SBERT path reuses job embeddings across requests to the same corpus and computes each résumé embedding separately.

The separate `evaluation/model_comparison.ipynb` covers the offline comparison. `scripts.evaluate_real` compares TF-IDF, LSI and SBERT on the same collected postings and labeled profiles. `scripts.evaluate` runs the fictional diagnostic set.
