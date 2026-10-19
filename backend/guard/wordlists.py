"""Union of built-in lists and the team's spec/word_lists/*.txt files (one entry per line, # comments)."""

from __future__ import annotations

import config

GUARD_DIR = config.WORD_LISTS_DIR


def team_list(name: str) -> list[str]:
    path = GUARD_DIR / f"{name}.txt"
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]
