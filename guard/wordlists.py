"""Union of built-in lists and the team's guard/*.txt files (one entry per line, # comments)."""

from __future__ import annotations

from pathlib import Path

GUARD_DIR = Path(__file__).resolve().parent


def team_list(name: str) -> list[str]:
    path = GUARD_DIR / f"{name}.txt"
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]
