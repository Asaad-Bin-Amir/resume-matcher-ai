# Resume Matcher AI

A CPU-friendly, API-key-free foundation for the Applied AI and Machine Learning virtual internship. Week 1 generates a deterministic synthetic dataset; later weeks can add taxonomy, ranking, safety, and API modules.

## Setup and run

1. Clone the repository and enter it:
   ```bash
   git clone https://github.com/Asaad-Bin-Amir/resume-matcher-ai.git
   cd resume-matcher-ai
   ```
2. Create and activate a virtual environment, then install the pinned dependencies and package:
   ```bash
   python -m venv .venv
   # Linux/macOS: source .venv/bin/activate
   # Windows PowerShell: .venv/Scripts/Activate.ps1
   python -m pip install -r requirements.txt
   python -m pip install -e .
   ```
3. Generate the seed-42 datasets and run the test suite:
   ```bash
   python -m matcher.data_gen --seed 42
   python -m pytest -q
   ```

The generator writes `candidates.jsonl`, `jobs.jsonl`, and `applications.jsonl` under `data/synthetic/`. Generated files are ignored by Git; rerunning with the same seed produces byte-identical contents. It uses only Python's standard library and does not require API credentials. `.env.example` contains placeholders only.

## Normalize skills

`data/taxonomy.json` maps raw aliases to canonical skills. Extract skills from resume text with:

```python
from matcher.taxonomy.normalizer import extract_skills

extract_skills("NodeJS, Vue 3, C++, sklearn")
```

The result contains sorted unique `canonical_skills` and the exact, unique raw strings in `matched_aliases`. Matching is case-insensitive and token-boundary-aware to avoid substring false positives such as matching Go in “Google”.
