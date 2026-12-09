"""Generate deterministic synthetic candidates, jobs, and application outcomes."""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DATA_START = datetime(2025, 1, 1, tzinfo=timezone.utc)
DATA_END = datetime(2025, 6, 30, 23, 59, 59, tzinfo=timezone.utc)

CITIES = (
    "New York", "San Francisco", "Chicago", "Austin", "Seattle", "Boston",
    "Denver", "Atlanta", "Toronto", "London", "Dublin", "Singapore",
)
SKILL_VARIANTS = {
    "Python": ("Python", "python ", "PYTHON"),
    "Node.js": ("Node.js", "NodeJS", "node.js "),
    "JavaScript": ("JavaScript", "javascript ", "JS"),
    "SQL": ("SQL", "sql ", "Sql"),
    "scikit-learn": ("scikit-learn", "Scikit-learn", "sklearn"),
    "AWS": ("AWS", "aws ", "Amazon Web Services"),
    "Docker": ("Docker", "docker ", "DOCKER"),
    "Java": ("Java", "java ", "JAVA"),
    "React": ("React", "react ", "React.js"),
    "PyTorch": ("PyTorch", "pytorch ", "Torch"),
    "Communication": ("Communication", "communication "),
    "Leadership": ("Leadership", "leadership "),
}
SKILLS = tuple(SKILL_VARIANTS)
JOB_TITLES = (
    "Machine Learning Engineer", "Data Scientist", "Backend Engineer",
    "AI Research Associate", "Data Analyst", "Full Stack Developer",
    "MLOps Engineer", "Applied Scientist", "Software Engineer",
    "Business Intelligence Analyst",
)


def _timestamp(rng: random.Random, start: datetime, end: datetime) -> datetime:
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, seconds))


def _format_timestamp(value: datetime) -> str:
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def _canonical_skill(raw_skill: str) -> str:
    normalized = raw_skill.strip().casefold()
    aliases = {
        "nodejs": "Node.js",
        "node.js": "Node.js",
        "js": "JavaScript",
        "sklearn": "scikit-learn",
        "torch": "PyTorch",
        "amazon web services": "AWS",
    }
    if normalized in aliases:
        return aliases[normalized]
    return next(
        (skill for skill in SKILLS if skill.casefold() == normalized),
        normalized,
    )


def _make_candidates(rng: random.Random) -> list[dict[str, Any]]:
    candidates = []
    for index in range(300):
        if index == 0:
            years_exp, raw_skills = 0, ["Python", "Node.js"]
        elif index == 1:
            years_exp, raw_skills = 1, ["python ", "NodeJS"]
        elif index == 2:
            years_exp, raw_skills = 0, []
        else:
            years_exp = rng.choice((0, 0, 1, *range(2, 16)))
            if rng.random() < 0.18:
                raw_skills = [
                    rng.choice(variants)
                    for variants in rng.sample(list(SKILL_VARIANTS.values()), rng.randint(0, 2))
                ]
            else:
                selected = rng.sample(list(SKILL_VARIANTS), rng.randint(2, 6))
                raw_skills = [rng.choice(SKILL_VARIANTS[skill]) for skill in selected]

        city = rng.choice(CITIES)
        skills_text = ", ".join(raw_skills) if raw_skills else "Skills not listed"
        candidates.append({
            "candidate_id": f"candidate_{index + 1:03d}",
            "city": city,
            "years_exp": years_exp,
            "raw_skills": raw_skills,
            "resume_text": (
                f"Candidate based in {city} with {years_exp} years of experience. "
                f"Skills: {skills_text}."
            ),
        })
    return candidates


def _make_jobs(rng: random.Random) -> list[dict[str, Any]]:
    latest_created = DATA_END - timedelta(days=30)
    jobs = []
    for index in range(60):
        if index == 0:
            required = ["Python", "Node.js"]
            created_at = DATA_START
        else:
            required = [
                rng.choice(SKILL_VARIANTS[skill])
                for skill in rng.sample(list(SKILLS), rng.randint(2, 4))
            ]
            created_at = _timestamp(rng, DATA_START, latest_created)
        required_canonical = {_canonical_skill(skill) for skill in required}
        available_preferred = [skill for skill in SKILLS if skill not in required_canonical]
        preferred = [
            rng.choice(SKILL_VARIANTS[skill])
            for skill in rng.sample(available_preferred, rng.randint(1, min(3, len(available_preferred))))
        ]
        jobs.append({
            "job_id": f"job_{index + 1:03d}",
            "title": rng.choice(JOB_TITLES),
            "required_skills": required,
            "preferred_skills": preferred,
            "created_at": _format_timestamp(created_at),
        })
    return jobs


def _make_applications(
    rng: random.Random,
    candidates: list[dict[str, Any]],
    jobs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    applications = []
    for job_index, job in enumerate(jobs):
        required = {_canonical_skill(skill) for skill in job["required_skills"]}
        job_created = datetime.fromisoformat(job["created_at"].replace("Z", "+00:00"))
        for candidate_index, candidate in enumerate(rng.sample(candidates, 20)):
            candidate_skills = {_canonical_skill(skill) for skill in candidate["raw_skills"]}
            overlap = len(required & candidate_skills) / len(required)
            experience_signal = min(candidate["years_exp"] / 20, 0.15)
            shortlist_probability = min(0.9, 0.08 + 0.62 * overlap + experience_signal)
            if job_index == 0 and candidate_index == 0:
                applied_at = DATA_START
            elif job_index == len(jobs) - 1 and candidate_index == 19:
                applied_at = DATA_END
            else:
                applied_at = _timestamp(rng, job_created, DATA_END)
            applications.append({
                "candidate_id": candidate["candidate_id"],
                "job_id": job["job_id"],
                "applied_at": _format_timestamp(applied_at),
                "shortlisted": int(rng.random() < shortlist_probability),
            })
    return sorted(
        applications,
        key=lambda item: (item["applied_at"], item["candidate_id"], item["job_id"]),
    )


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
            output.write("\n")


def generate_dataset(output_dir: Path, seed: int = 42) -> dict[str, Path]:
    """Write the three JSONL datasets and return their paths."""
    rng = random.Random(seed)
    candidates = _make_candidates(rng)
    jobs = _make_jobs(rng)
    applications = _make_applications(rng, candidates, jobs)

    output_dir.mkdir(parents=True, exist_ok=True)
    records_by_name = {
        "candidates.jsonl": candidates,
        "jobs.jsonl": jobs,
        "applications.jsonl": applications,
    }
    paths = {}
    for filename, records in records_by_name.items():
        path = output_dir / filename
        _write_jsonl(path, records)
        paths[filename] = path
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42, help="random seed (default: 42)")
    parser.add_argument(
        "--output-dir", type=Path, default=Path("data/synthetic"),
        help="directory for JSONL output (default: data/synthetic)",
    )
    args = parser.parse_args()
    generated = generate_dataset(args.output_dir, args.seed)
    for name, path in generated.items():
        print(f"Wrote {path} ({sum(1 for _ in path.open(encoding='utf-8'))} records)")


if __name__ == "__main__":
    main()
