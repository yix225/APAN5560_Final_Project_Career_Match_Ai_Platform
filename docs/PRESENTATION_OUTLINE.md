# Three slides, three minutes — APAN 5560 (V4)

**Project due:** Thursday, December 10, 2026, 11:59 p.m. **Class presentation:** Friday, December 11, 2026, 3 minutes/project.

## Slide 1 — Problem and data (~45 seconds)

- Problem: job seekers need transparent information about resume fit, visible skill gaps and ways to improve interview preparation.
- CareerMatch AI inputs: one uploaded resume and a list of job descriptions, either sample or user supplied.
- Be explicit that the initial 12 jobs and 5 labeled evaluation resumes are **fictional**, not a real external benchmark; replace with properly sourced data for final conclusions.
- Visual: website upload + one job match.

## Slide 2 — Approach (~75 seconds)

- **Controlled comparison:** TF-IDF baseline vs LSI (TF-IDF + truncated SVD) vs pretrained Sentence-BERT, applied to **the same** resume/JDs.
- Skill coverage and a transparent 60% text similarity + 40% observed skill coverage compatibility index (not a hiring probability).
- What-if re-scores just the hypothetical skill evidence; does not alter semantic similarity.
- **Generative AI:** LLM writes targeted interview questions, evaluates a written answer, and suggests edits grounded in resume evidence.
- Visual: simple pipeline + a chart exported from the **offline evaluation notebook**.

## Slide 3 — Quantitative results and lessons (~60 seconds)

- Show **genuinely measured** P@5, Recall@5, NDCG@5 for all three methods on a **human-labeled** test set. If only synthetic data was used, label it as such and avoid claims of generalization.
- Show verified what-if behavior and one real generated interview question with human assessment of relevance/unsupported claims.
- Lessons: keyword overlap vs latent topics vs pretrained representations; short training corpora can hurt LSI; SBERT's score isn't directly calibrated to TF-IDF; LLM output requires grounding review.
- Limitations: dataset size and sampling, skills not mentioned vs skills not possessed, weight choices, possible hallucinations and bias.

If the instructor strictly limits the deck to 3 slides, keep demo screenshots within these slides. Do not spend the whole three-minute slot reading a table of percentages.
