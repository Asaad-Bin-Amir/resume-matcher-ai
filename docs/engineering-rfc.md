# Engineering RFC: Explainable Resume-to-Job Matching

**Status:** Proposed  
**Scope:** Week 1 design for 50,000 candidate profiles and 5,000 active jobs

## 1. Two-stage architecture flow

**Stage 1 — fast recall.** On candidate-profile updates, normalize skills and maintain a reverse index from canonical skill IDs to candidate IDs; store a versioned resume embedding alongside it when the embedding model is available. For a job query, union candidates matching mandatory skills, then augment recall with approximate-nearest-neighbor vector results. Deduplicate and cheaply rank this pool, returning at most 100 candidates. Target **under 25 ms p95** for retrieval on a warm CPU service at the stated data volume.

**Stage 2 — explainable re-ranking.** For each of those at most 100 candidates, compare canonical mandatory and preferred skills, calculate semantic similarity from the resume and job text, and apply a small, bounded experience fit signal. Calibrate nonnegative component weights against blinded match-quality judgments on the validation period (initial weights: 50 required-skill, 20 preferred-skill, 20 semantic, 10 experience points); freeze and version the weights for each release. Return a 0–100 relevance score, matched and missing mandatory skills, and the per-component points that sum to that score. It is a calibrated matching index, **not** a probability of being hired. Target **under 100 ms p95** for re-ranking all 100 candidates on CPU. A missing mandatory skill lowers the score and is reported; it is not silently hidden behind a high semantic score. If a job has a genuine non-negotiable eligibility rule, represent it separately as an explicit employer-defined filter, not an inferred model rule.

Both stages use the same taxonomy version and record their model/index versions. Cache normalized job requirements and invalidate affected candidate index entries when a profile changes. The **end-to-end `POST /match` target is under 150 ms p95**, including retrieval, re-ranking, orchestration, and response serialization; the stage budgets leave up to 25 ms for service overhead. Measure the complete request and each stage on deployment hardware at the stated data volume; these are service-level goals, not assumed guarantees.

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

Required-skill points reflect coverage of the mandatory set; preferred-skill points reflect coverage of the preferred set. Their maximums are the versioned component weights (50/20/20/10 in this example); validation may tune the weights, but they remain nonnegative and total 100. Semantic similarity and experience fit are bounded contributions, not substitutes for listing missing requirements. An upskilling tip is generated from verified missing skills only; when none are missing, it says so rather than inventing a gap. API clients can explain a score by showing the component points and the explicit skill lists.

## 4. Anti-leakage split, fairness, and fallback policy

Split labeled application outcomes **chronologically**: January–April for training, May for validation/model selection, and June for the final test. Random splitting can put later outcomes in training while evaluating on earlier ones, overstating performance by leaking time-dependent hiring patterns. Build each feature from information available at application time; exclude post-application profile edits and outcomes. Report a separate cold-start evaluation for candidates or jobs absent from training, since the chronological split alone does not measure that case.

Do not use **city, gender, age, or university name** as ranking features. City may be used only as an explicit, job-related location/eligibility constraint chosen by the employer or candidate, not as a proxy for candidate quality. Keep protected or sensitive attributes out of scoring and use only appropriately governed, access-controlled aggregate data for fairness audits. Monitor selection and error-rate disparities across legally and ethically appropriate groups; investigate and mitigate disparities before deployment. A score is decision support, not an automatic hiring decision.

If embeddings, learned re-ranker weights, or any optional LLM component fail to load or become unavailable, continue with deterministic rules: canonical mandatory-skill coverage and preferred-skill coverage with fallback weights of 80/20, renormalized to a 0–100 score. Semantic and experience breakdown entries remain present with `score: 0` and `max: 0`, so the component points still sum to the score. The score remains a rule-based matching index, not an inferred probability. Mark `model_version` as `lexical-fallback-v1` so clients can disclose degraded semantic matching; keep the response shape and generate tips from missing skills using a fixed template. No LLM is required in the online scoring path. Never return fabricated embeddings, silently serve stale vectors, or fail with a success-shaped but misleading score. Log the failure and alert operators.
