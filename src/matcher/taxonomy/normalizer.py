"""Normalize resume text against the project's canonical skill taxonomy."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

_TAXONOMY_PATH = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"
_TOKEN_BOUNDARY = r"(?<![A-Za-z0-9_+#.]){}(?![A-Za-z0-9_+#]|\.(?=[A-Za-z0-9_+#.]))"


@lru_cache(maxsize=1)
def _compiled_aliases() -> tuple[tuple[str, re.Pattern[str]], ...]:
    """Load and compile aliases once, rejecting ambiguous taxonomy entries."""
    with _TAXONOMY_PATH.open(encoding="utf-8") as taxonomy_file:
        taxonomy = json.load(taxonomy_file)

    if not isinstance(taxonomy, dict):
        raise ValueError("Skill taxonomy must be a JSON object")

    compiled: list[tuple[str, re.Pattern[str]]] = []
    alias_owners: dict[str, str] = {}
    for canonical_skill, aliases in taxonomy.items():
        if not isinstance(canonical_skill, str) or not isinstance(aliases, list):
            raise ValueError("Each taxonomy entry must map a skill name to an alias list")
        if not aliases:
            raise ValueError(f"Skill {canonical_skill!r} must have at least one alias")
        for alias in aliases:
            if not isinstance(alias, str) or not alias.strip():
                raise ValueError(f"Skill {canonical_skill!r} has an invalid alias")
            normalized_alias = alias.casefold()
            owner = alias_owners.get(normalized_alias)
            if owner is not None and owner != canonical_skill:
                raise ValueError(
                    f"Alias {alias!r} is assigned to both {owner!r} and {canonical_skill!r}"
                )
            alias_owners[normalized_alias] = canonical_skill
            pattern = re.compile(
                _TOKEN_BOUNDARY.format(re.escape(alias)),
                flags=re.IGNORECASE,
            )
            compiled.append((canonical_skill, pattern))

    return tuple(compiled)


def extract_skills(text: str) -> dict[str, list[str]]:
    """Return sorted canonical skills and unique raw alias matches from text."""
    canonical_skills: set[str] = set()
    matched_aliases: set[str] = set()

    for canonical_skill, pattern in _compiled_aliases():
        for match in pattern.finditer(text):
            canonical_skills.add(canonical_skill)
            matched_aliases.add(match.group(0))

    return {
        "canonical_skills": sorted(canonical_skills),
        "matched_aliases": sorted(matched_aliases, key=lambda value: (value.casefold(), value)),
    }
