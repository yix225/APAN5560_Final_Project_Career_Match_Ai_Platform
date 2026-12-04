# CareerMatch AI submission QA

Reviewed on December 3, 2026, from upstream commit `47087f5`.

## Changes and verification

| Finding | Change and evidence |
| --- | --- |
| The checked-in ranking CSV marked one profile per method complete although the repository contains 20 profiles. The notebook could graph that snapshot as a completed comparison. | Reran the experiment on all 20 labeled profiles and 80 collected postings. Every method reports its completed and expected counts. The script writes failures and returns a failing exit status for incomplete runs. The notebook checks coverage against the current profile file and its old embedded chart was cleared. |
| Switching jobs while coach requests were pending could display the previous role's questions under the new role. A failed matching request could also send a different resume to the coach while retaining the old job result. | Kept the successful match input with its results, ignored responses for superseded selections, and reset the answer when the role or question changed. Exercised the event handlers with delayed responses and a failed match. The old copy reproduced all three failures. The updated copy passed the same checks. |
| The web flow hid the matched resume term and the coach's grounding, and skill-gap coverage always showed a denominator of five. | Displayed the matched term, question grounding and answer points. Gap coverage now uses the number of recommendations actually shown. Verified using a two-job response in the frontend event test. |
| A direct Docker build omitted SBERT by default while FastAPI selected SBERT. | Aligned the Dockerfile build argument with Compose and the application default. Reviewed the configuration. A clean Docker build and first SBERT inference remain open. |

**Executed checks.** All 18 pytest tests passed. Local Uvicorn HTTP verified the homepage, Swagger and OpenAPI, TXT upload, loading 80 real postings, LSI returning five matches, the What-if score increase, and the coach's configuration error. Node verified the frontend event handlers with a simulated DOM and responses. The environment lacked a runnable Chromium executable, Docker, SBERT dependencies and a configured LLM for live testing. The LLM schema is covered by a mocked-provider test.

## Ranking results

The source dataset contains 369 raw Greenhouse rows and a cleaned, sampled set of 80 postings from Airbnb, Cloudflare, Databricks, Figma and Stripe. The 20 resume-like test profiles have repository-provided relevance labels. Their origin and whether they received independent review should be recorded before submission. These scores measure agreement with the supplied labels for this corpus.

| Method | Profiles | P@5 | Recall@5 | NDCG@5 (60/40) | NDCG@5 (text only) | NDCG change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TF-IDF | 20/20 | 0.2900 | 0.5467 | 0.4250 | 0.6014 | −0.1764 |
| LSI | 20/20 | 0.3000 | 0.5292 | 0.4731 | 0.5061 | −0.0330 |
| SBERT | 0/20 | — | — | — | — | — |

The text-only comparison uses the same similarity output, inputs, relevance labels, score precision, and tie-break. LSI improved for 8 profiles, tied for 2 and declined for 10 with the skill component. For example, R003 improved from 0.0000 to 0.6131 and R020 declined from 1.0000 to 0.5706. Both effects are visible in the per-profile CSV. The strongest current claim is that the skill component can help some cases and hurt others. Report the fixed 60/40 rule as a heuristic and complete the same ablation for SBERT before recommending a weight or an engine.

Full test output is in [real_model_metrics.csv](../results/real_model_metrics.csv), [real_model_details.csv](../results/real_model_details.csv) and [evaluation_failures.csv](../results/evaluation_failures.csv). Results were reproduced with Python 3.12, scikit-learn 1.8.0, NumPy 2.3.5 and pandas 2.2.3.

## Checks before the final submission

1. **Fresh Docker build.** Follow the [startup instructions](../README.md#start-the-website-docker) from a fresh checkout. Confirm that the default SBERT path returns Top 5 after the first model download, then run the same flow with `JOB_DATA_SOURCE=real`. Use Swagger at `/docs` to verify `POST /api/match` and `POST /api/simulate`. Record the tested commit, operating system and whether the model was already cached.
2. **Complete the ranking run.** Install the evaluation and SBERT dependencies and run `python -m scripts.evaluate_real`. Check for 20/20 and an empty failure CSV for every method. Review the labeling procedure and document the dataset source and limits. Include the text-only comparison and one result in each direction.
3. **Check live coach output.** With the team's provider configured, generate five questions and score one answer on an anonymized or fictional profile. Manually verify the claims against the resume and JD. The repository includes two archived Gemini cases and blank review forms. For a stronger comparison, provide both variants with the same resume and JD, then vary only the structured skill context and prompt.
4. **Package the course deliverables.** Submit the GitHub link, report and presentation by December 10 at 11:59 p.m. Document how the FastAPI service relates to the Assignment 1 API. The report needs the problem and data, approach, quantitative results, lessons and each member's actual contribution. Prepare three slides for the December 11 three-minute presentation. The recorded video is optional under the instructor's November 21 announcement.

Course references include the [assignment](https://courseworks2.columbia.edu/courses/253746/assignments/1702728), the instructor's November 20 clarification to Group 6 and the November 21 class announcement. The clarification allows pretrained models and external API access and emphasizes structured skill extraction, custom matching and quantitative evidence.
