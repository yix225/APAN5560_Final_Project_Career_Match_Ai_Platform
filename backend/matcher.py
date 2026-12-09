"""Explainable resume-to-job matching with LSI, optional SBERT and baseline TF-IDF.

The score is a *heuristic* compatibility index, not a hiring probability.
A what-if change updates only the transparent skill component, holding the
original semantic component fixed to preserve stable comparisons.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Iterable

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.skills import extract_skills, skill_mentions

SEMANTIC_WEIGHT = 0.6
SKILL_WEIGHT = 0.4
SBERT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SBERT_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


@dataclass(frozen=True)
class Match:
    job_id: str
    title: str
    company: str
    location: str
    description: str
    score: float
    skill_coverage: float
    semantic_similarity: float
    jd_skills: frozenset[str]
    resume_skills: frozenset[str]
    matching_skills: frozenset[str]
    unevidenced_skills: frozenset[str]
    evidence: dict[str, str]


def _tfidf_matrices(resume: str, jobs: list[str]):
    """Fit a shared vocabulary on JDs only; transform the resume as a new query.

    This prevents a candidate's resume from influencing the fitted model and
    makes TF-IDF and LSI use the same lexical input representation.
    """
    if not jobs:
        return None
    try:
        v = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=10000)
        job_matrix = v.fit_transform(jobs)
        return v.transform([resume]), job_matrix
    except ValueError:
        return None


def _tfidf_similarities(resume: str, jobs: list[str]):
    pair = _tfidf_matrices(resume, jobs)
    if pair is None:
        return [0.0] * len(jobs)
    resume_vec, job_vec = pair
    return np.clip(cosine_similarity(resume_vec, job_vec).ravel(), 0, 1).tolist()


def _lsi_similarities(resume: str, jobs: list[str]) -> tuple[list[float], str]:
    if not jobs:
        return [], "lsi"
    pair = _tfidf_matrices(resume, jobs)
    if pair is None:
        return [0.0] * len(jobs), "lsi"
    resume_vec, job_vec = pair
    max_rank = min(job_vec.shape[0] - 1, job_vec.shape[1] - 1)
    if max_rank < 2:
        return np.clip(cosine_similarity(resume_vec, job_vec).ravel(), 0, 1).tolist(), "tfidf_fallback"
    k = min(16, max(2, max_rank // 2))
    # LSI learns topic axes from the JOB CORPUS; resume is projected as a query.
    svd = TruncatedSVD(n_components=k, random_state=42)
    jobs_latent = svd.fit_transform(job_vec)
    resume_latent = svd.transform(resume_vec)
    denom = np.linalg.norm(jobs_latent, axis=1) * np.linalg.norm(resume_latent)
    raw = jobs_latent @ resume_latent.ravel()
    sim = np.divide(raw, denom, out=np.zeros_like(raw), where=denom > 1e-12)
    return np.clip(sim, 0, 1).tolist(), "lsi"


@lru_cache(maxsize=1)
def _sbert():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(SBERT_MODEL, revision=SBERT_REVISION)


def has_sbert() -> bool:
    from importlib.util import find_spec
    return find_spec("sentence_transformers") is not None


def _text_chunks(text: str, *, chunk_words: int = 110, overlap: int = 20, max_chunks: int = 32) -> list[str]:
    """Short overlapping chunks reduce SBERT's long-document truncation.

    This remains an approximation (word chunks, not tokenizer-aligned) and
    the 32-chunk cap should be disclosed when evaluating longer documents.
    """
    words = text.split()
    if not words:
        return [""]
    step = chunk_words - overlap
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + chunk_words]))
        if start + chunk_words >= len(words) or len(chunks) >= max_chunks:
            break
    return chunks


def _sbert_vectors(texts: tuple[str, ...]):
    chunks = []
    bounds = []
    for text in texts:
        start = len(chunks)
        chunks.extend(_text_chunks(text))
        bounds.append((start, len(chunks)))
    vectors = _sbert().encode(chunks, normalize_embeddings=True, convert_to_numpy=True)
    pooled = []
    for start, end in bounds:
        vec = vectors[start:end].mean(axis=0)
        pooled.append(vec / max(np.linalg.norm(vec), 1e-12))
    return np.asarray(pooled)


@lru_cache(maxsize=4)
def _sbert_job_vectors(jobs: tuple[str, ...]):
    return _sbert_vectors(jobs)


def _sbert_similarities(resume: str, jobs: list[str]):
    if not jobs:
        return []
    if not has_sbert():
        raise ValueError("SBERT is not installed. Install the optional dependencies or use TF-IDF or LSI.")
    try:
        job_vectors = _sbert_job_vectors(tuple(jobs))
        resume_vector = _sbert_vectors((resume,))[0]
    except Exception as exc:
        raise RuntimeError("SBERT could not run. Check first-run internet access and the model cache, or use TF-IDF or LSI.") from exc
    return np.clip(job_vectors @ resume_vector, 0, 1).tolist()


def similarities(resume: str, jobs: list[str], engine: str) -> tuple[list[float], str]:
    if engine == "lsi":
        return _lsi_similarities(resume, jobs)
    if engine == "sbert":
        return _sbert_similarities(resume, jobs), "sbert"
    if engine == "tfidf":
        return _tfidf_similarities(resume, jobs), "tfidf"
    raise ValueError("engine must be 'lsi', 'sbert', or 'tfidf'")


def score_components(resume_skills: Iterable[str], jd_skills: Iterable[str], sim: float) -> tuple[float, float]:
    r, j = set(resume_skills), set(jd_skills)
    coverage = len(r & j) / len(j) if j else 0.0
    semantic = min(1.0, max(0.0, float(sim)))
    score = (SEMANTIC_WEIGHT * semantic + SKILL_WEIGHT * coverage) * 100 if j else semantic * 100
    return round(score, 1), round(coverage, 4)


@lru_cache(maxsize=256)
def _job_skills(description: str) -> frozenset[str]:
    return frozenset(extract_skills(description))


def match_jobs(resume: str, jobs: list[dict], engine: str = "lsi") -> tuple[list[Match], str]:
    resume_evidence = skill_mentions(resume)
    rs = frozenset(resume_evidence)
    sims, effective_engine = similarities(resume, [str(j.get("description", "")) for j in jobs], engine)
    results = []
    for i, (job, sim) in enumerate(zip(jobs, sims)):
        jd = _job_skills(str(job.get("description", "")))
        common = rs & jd
        score, coverage = score_components(rs, jd, sim)
        results.append(Match(
            job_id=str(job.get("id", f"J{i+1:02d}")),
            title=str(job.get("title", "Unknown role")),
            company=str(job.get("company", "Unspecified")),
            location=str(job.get("location", "Unspecified")),
            description=str(job.get("description", "")),
            score=score, skill_coverage=coverage, semantic_similarity=float(sim),
            jd_skills=jd, resume_skills=rs, matching_skills=common,
            unevidenced_skills=jd - rs,
            evidence={s: resume_evidence[s] for s in sorted(common)}
        ))
    return sorted(results, key=lambda x: (-x.score, x.job_id)), effective_engine


def simulate(match: Match, added_skills: Iterable[str]) -> Match:
    updated = match.resume_skills | frozenset(added_skills)
    score, coverage = score_components(updated, match.jd_skills, match.semantic_similarity)
    return replace(match, score=score, skill_coverage=coverage, resume_skills=updated,
                   matching_skills=updated & match.jd_skills,
                   unevidenced_skills=match.jd_skills - updated)


def priority_gaps(matches: list[Match], top: int = 5) -> list[dict]:
    counts: dict[str, int] = {}
    for match in matches[:top]:
        for skill in match.unevidenced_skills:
            counts[skill] = counts.get(skill, 0) + 1
    return [{"skill": skill, "job_count": count} for skill, count in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]


def text_score(similarity: float) -> float:
    return round(100 * similarity, 1)


def rank_by_text(matches: list[Match]) -> list[Match]:
    return sorted(matches, key=lambda match: (-text_score(match.semantic_similarity), match.job_id))


def public_match(match: Match) -> dict:
    return {
        "job_id": match.job_id, "title": match.title, "company": match.company,
        "location": match.location, "description": match.description,
        "score": match.score,
        "score_label": "heuristic compatibility index, NOT probability of hiring",
        "text_score": text_score(match.semantic_similarity),
        "semantic_similarity": round(match.semantic_similarity, 4),
        "skill_coverage": match.skill_coverage,
        "matching_skills": sorted(match.matching_skills),
        "unevidenced_skills": sorted(match.unevidenced_skills),
        "evidence": match.evidence,
        "jd_skills": sorted(match.jd_skills),
    }
