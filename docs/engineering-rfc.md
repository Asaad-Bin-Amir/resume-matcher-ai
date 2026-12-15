# Engineering RFC: Explainable Resume-to-Job Matching

**Status:** Proposed  
**Scope:** Week 1 design for 50,000 candidate profiles and 5,000 active jobs

## 1. Two-stage architecture flow

**Stage 1 — fast recall.** On candidate-profile updates, normalize skills and maintain a reverse index from canonical skill IDs to candidate IDs; store a versioned resume embedding alongside it when the embedding model is available. For a job query, union candidates matching mandatory skills, then augment recall with approximate-nearest-neighbor vector results. Deduplicate and cheaply rank this pool, returning at most 100 candidates. Target **under 25 ms p95** for retrieval on a warm CPU service at the stated data volume. Measure end-to-end retrieval, including index lookup, on the deployment hardware; do not treat this target as met until benchmarked.

**Stage 2 — explainable re-ranking.** For each of those at most 100 candidates, compare canonical mandatory and preferred skills, calculate semantic similarity from the resume and job text, and apply a small, bounded experience fit signal. Return a 0–100 score, matched and missing mandatory skills, and component scores. Target **under 125 ms p95** for re-ranking all 100 candidates on CPU. A missing mandatory skill lowers the score and is reported; it is not silently hidden behind a high semantic score. If a job has a genuine non-negotiable eligibility rule, represent it separately as an explicit employer-defined filter, not an inferred model rule.

Both stages use the same taxonomy version and record their model/index versions. Cache normalized job requirements and invalidate affected candidate index entries when a profile changes. Latency targets are service-level goals to verify with load tests, not assumed guarantees.

## 2. Canonical skill taxonomy design

Map trimmed, case-folded input aliases through a curated, versioned alias table to stable canonical IDs; retain the original text for display and auditing. Unknown skills remain available as unnormalized text and do not become false matches. Example aliases:

| Input aliases | Canonical skill |
|---|---|
| `Vue3`, `Vue.js`, `Vue` | `vue` |
| `scikit-learn`, `sklearn` | `scikit-learn` |
| `Postgres`, `PostgreSQL` | `postgresql` |
| `Node.js`, `NodeJS` | `node.js` |
| `React.js`, `ReactJS` | `react` |
| `PyTorch`, `torch` | `pytorch` |
| `K8s`, `Kubernetes` | `kubernetes` |
| `Amazon Web Services`, `AWS` | `aws` |
| `Google Cloud Platform`, `GCP` | `gcp` |
| `C Sharp`, `C#` | `c-sharp` |

Job requirements carry an explicit `mandatory` or `preferred` designation supplied by the employer. Mandatory requirements determine `matched_required` and `missing_required`; preferred skills add a smaller score contribution and never appear as mandatory gaps. The system must not infer that a preferred skill is required.

## 3. Explainable API JSON contract

Week 3's `POST /match` response returns one object per ranked candidate. Scores are rounded to whole numbers; each `score_breakdown` component is awarded points out of its stated maximum, and the component points sum to `score`.

```json
{
  "candidate_id": "candidate_042",
  "job_id": "job_007",
  "score": 82,
  "matched_required": ["python", "postgresql"],
  "missing_required": ["docker"],
  "score_breakdown": {
    "required_skills": {"score": 42, "max": 50},
    "preferred_skills": {"score": 16, "max": 20},
    "semantic_similarity": {"score": 18, "max": 20},
    "experience_fit": {"score": 6, "max": 10}
  },
  "model_version": "hybrid-v1.0",
  "upskilling_tip": "Consider building a practical Docker project to address the missing required skill."
}
```

Required-skill points reflect coverage of the mandatory set; preferred-skill points reflect coverage of the preferred set. Semantic similarity and experience fit are bounded contributions, not substitutes for listing missing requirements. An upskilling tip is generated from verified missing skills only; when none are missing, it says so rather than inventing a gap. API clients can explain a score by showing the component points and the explicit skill lists.

## 4. Anti-leakage split, fairness, and fallback policy

Split labeled application outcomes **chronologically**: January–April for training, May for validation/model selection, and June for the final test. Random splitting can put later outcomes in training while evaluating on earlier ones, overstating performance by leaking time-dependent hiring patterns. Build each feature from information available at application time; exclude post-application profile edits and outcomes. Report a separate cold-start evaluation for candidates or jobs absent from training, since the chronological split alone does not measure that case.

Do not use **city, gender, age, or university name** as ranking features. City may be used only as an explicit, job-related location/eligibility constraint chosen by the employer or candidate, not as a proxy for candidate quality. Keep protected or sensitive attributes out of scoring and use only appropriately governed, access-controlled aggregate data for fairness audits. Monitor selection and error-rate disparities across legally and ethically appropriate groups; investigate and mitigate disparities before deployment. A score is decision support, not an automatic hiring decision.

If the embedding model fails to load or becomes unavailable, continue with the canonical-skill inverted index and deterministic skill-based scoring. Mark the response's `model_version` as `lexical-fallback-v1` so clients can disclose degraded semantic matching; never return fabricated embeddings, silently serve stale vectors, or fail closed with misleading scores. Log the failure and alert operators, while preserving the same response shape.
