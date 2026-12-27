import json
from pathlib import Path

import pytest

from matcher.taxonomy.normalizer import extract_skills

TAXONOMY_PATH = Path(__file__).resolve().parents[1] / "data" / "taxonomy.json"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Python3 and py", ["python"]),
        ("NodeJS, Node.js, and node js", ["nodejs"]),
        ("Vue 3, Vue.js, VueJS", ["vue"]),
        ("sklearn and scikit learn", ["scikit-learn"]),
        ("Postgres, PostgreSQL, psql", ["postgresql"]),
        ("FastAPI and Fast API", ["fastapi"]),
        ("C++ and cpp", ["cpp"]),
        ("C# and C sharp", ["csharp"]),
        (".NET and ASP.NET", ["dotnet"]),
        ("Golang", ["go"]),
        ("PyTorch and torch", ["pytorch"]),
        ("Amazon Web Services and AWS", ["aws"]),
        ("K8s and Kubernetes", ["kubernetes"]),
        ("Power BI and PowerBI", ["powerbi"]),
        ("React.js and ReactJS", ["react"]),
    ],
)
def test_extracts_canonical_skills_for_aliases(text, expected):
    assert extract_skills(text)["canonical_skills"] == expected


def test_taxonomy_has_at_least_60_skills_and_80_aliases():
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))

    assert len(taxonomy) >= 60
    assert sum(len(aliases) for aliases in taxonomy.values()) >= 80


def test_punctuation_skills_match_without_partial_token_matches():
    result = extract_skills("C++, C#; .NET, and Node.js.")

    assert result["canonical_skills"] == ["cpp", "csharp", "dotnet", "nodejs"]
    assert result["matched_aliases"] == [".NET", "C#", "C++", "Node.js"]


def test_go_does_not_match_google_or_good():
    result = extract_skills("Google Sheets and good teamwork")

    assert result["canonical_skills"] == []
    assert result["matched_aliases"] == []


def test_standalone_go_matches():
    assert extract_skills("Experience with Go.")["canonical_skills"] == ["go"]


def test_r_does_not_match_react_or_words_containing_r():
    result = extract_skills("React is a framework; great teamwork.")

    assert result["canonical_skills"] == ["react"]
    assert "R" not in result["matched_aliases"]


def test_duplicate_occurrences_are_unique_in_output():
    result = extract_skills("Python python Python")

    assert result == {
        "canonical_skills": ["python"],
        "matched_aliases": ["Python", "python"],
    }


def test_canonical_skills_are_sorted_and_unique():
    result = extract_skills("Vue React Python, react, vue")

    assert result["canonical_skills"] == ["python", "react", "vue"]


def test_empty_or_whitespace_text_returns_empty_lists():
    assert extract_skills("") == {"canonical_skills": [], "matched_aliases": []}
    assert extract_skills(" \n\t ") == {"canonical_skills": [], "matched_aliases": []}


@pytest.mark.parametrize(
    "text",
    [
        "pythonista",
        "sklearned",
        "Node.jsx",
        "Google and good",
        "C++17",
        "C#developer",
    ],
)
def test_does_not_match_aliases_inside_larger_tokens(text):
    assert extract_skills(text)["canonical_skills"] == []


def test_matching_is_case_insensitive_and_preserves_raw_alias_text():
    result = extract_skills("PYTHON, nOdEjS")

    assert result == {
        "canonical_skills": ["nodejs", "python"],
        "matched_aliases": ["nOdEjS", "PYTHON"],
    }


def test_alias_matches_are_unique_even_when_repeated():
    result = extract_skills("NodeJS nodejs NODEJS")

    assert result["canonical_skills"] == ["nodejs"]
    assert result["matched_aliases"] == ["NODEJS", "NodeJS", "nodejs"]
