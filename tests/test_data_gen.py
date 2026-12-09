import json
from datetime import datetime, timezone

from matcher.data_gen import generate_dataset


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_same_seed_produces_byte_identical_files(tmp_path):
    first = generate_dataset(tmp_path / "first", seed=42)
    second = generate_dataset(tmp_path / "second", seed=42)

    assert first.keys() == second.keys()
    for filename in first:
        assert first[filename].read_bytes() == second[filename].read_bytes()


def test_dataset_shape_messiness_and_six_month_span(tmp_path):
    paths = generate_dataset(tmp_path, seed=42)
    candidates = _read_jsonl(paths["candidates.jsonl"])
    jobs = _read_jsonl(paths["jobs.jsonl"])
    applications = _read_jsonl(paths["applications.jsonl"])

    assert len(candidates) == 300
    assert len(jobs) == 60
    assert len(applications) == 1200
    assert {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"} <= candidates[0].keys()
    assert {"job_id", "title", "required_skills", "preferred_skills", "created_at"} <= jobs[0].keys()
    assert {"candidate_id", "job_id", "applied_at", "shortlisted"} <= applications[0].keys()
    assert candidates[0]["years_exp"] == 0
    assert candidates[2]["raw_skills"] == []
    assert "python " in {skill for candidate in candidates for skill in candidate["raw_skills"]}
    assert "NodeJS" in {skill for candidate in candidates for skill in candidate["raw_skills"]}
    assert {row["shortlisted"] for row in applications} <= {0, 1}

    applied = [datetime.fromisoformat(row["applied_at"].replace("Z", "+00:00")) for row in applications]
    assert min(applied) == datetime(2025, 1, 1, tzinfo=timezone.utc)
    assert max(applied) == datetime(2025, 6, 30, 23, 59, 59, tzinfo=timezone.utc)
