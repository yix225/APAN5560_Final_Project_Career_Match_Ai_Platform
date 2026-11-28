# CareerMatch AI — Final Report template (fill with REAL results)

**Course:** APAN 5560, Applied Generative AI  
**Team:** Xiyao Song, Yinuo Xu, Zexuan Yu

> This is a draft structure, not an assertion that the full study has been completed. Verify all numeric results with executed tests. Any metrics from the included synthetic evaluation must be labeled **fictional diagnostic only**.

## 1. Problem description and data used

- **Problem:** job seekers often cannot tell why a role matches their resume and how to improve their documented fit.
- **Goal:** rank relevant job descriptions, explain skill evidence/gaps, simulate the effects of documenting additional skills, and offer personalized interview practice.
- **Prototype:** PDF/TXT input + sample job descriptions. The included dataset comprises 12 **fictional** job descriptions and 5 **fictional** evaluation resumes with hand-authored relevant-job labels.
- **Final dataset:** [Insert actual dataset name, source URL, access/license, collection date, size, data fields, selection/cleaning procedure, privacy limitations and potential bias.]

## 2. Approach

**Baseline TF-IDF:** `TfidfVectorizer` word/bi-grams fitted on job descriptions, then a resume query transformed into the same feature space. Compare using cosine similarity.

**LSI:** apply `TruncatedSVD` to job-description TF-IDF to learn a small latent space, project the resume into it, and use cosine similarity. Very small corpora may require explicit TF-IDF fallback.

**Sentence-BERT:** pretrained `all-MiniLM-L6-v2` sentence-transformer embeddings with cosine similarity. Long resumes/JDs are chunked into overlapping word blocks and averaged, with a maximum chunk cap. This technique is not generative.

**Common explainable ranking:** use `60% × text similarity + 40% × JD skill coverage` when recognizable JD skills exist. The weights are illustrative, not fitted to hiring outcomes. The matching percentage is an **uncalibrated compatibility index**, not interview probability.

**What-if simulator:** add hypothetical skills to the explicit skill-evidence component; hold the baseline semantic component fixed so the effect is transparent.

**Generative AI:** an OpenAI-compatible or Ollama LLM generates tailored interview questions, provides answer feedback, and proposes evidence-grounded resume improvements. These features must be run with an actual provider and checked by people before reporting them as successful.

## 3. Results (include some quantitative results)

### 3.1 Ranking algorithm comparison

| Method | P@5 | Recall@5 | NDCG@5 | Notes |
| --- | ---: | ---: | ---: | --- |
| TF-IDF | [actual] | [actual] | [actual] | Keyword/phrase baseline |
| LSI/SVD | [actual] | [actual] | [actual] | Varies with corpus size and latent dimensions |
| SBERT | [actual] | [actual] | [actual] | Tested model and chunking policy |

Specify **sample size, labeling rubric, how ambiguous relevance was handled**, and whether ground truth was independently annotated. Do not compare raw compatibility percentages as if they were calibrated on the same scale.

### 3.2 What-if checks

[Insert count of nondecreasing changes for adding unmentioned JD skills; unchanged scores when adding no skill; count of bugs found/fixed.]

### 3.3 Generative module evaluation

[Insert number of interview questions and feedback instances, human rating rubric, relevance score, personalization score, unsupported-fact rate. Show an anonymized example based on synthetic data.]

## 4. Lessons learned

[Describe actual tradeoffs observed: TF-IDF keyword matching, LSI dataset sensitivity, SBERT embedding usefulness/limitations, explainability, transparent assumptions, and factual verification of generated content.]

## 5. Description of each member's contribution

- Xiyao Song: [Only actual work; code, experiments, evaluation or design.]
- Yinuo Xu: [Only actual work.]
- Zexuan Yu: [Only actual work.]

## References

[Actual dataset and model cards, methods, libraries, API/provider docs with dates/licenses as appropriate.]
