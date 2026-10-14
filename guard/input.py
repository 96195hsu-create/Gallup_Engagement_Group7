"""Input guard validate_input(text, kind) (SPEC 9.1)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from guard.defaults import INJECTION_PATTERNS
from guard.wordlists import team_list


@dataclass
class InputCheck:
    ok: bool
    reply_key: str | None = None  # REFUSAL_INPUT | INPUT_BLOCKED
    hit: str | None = None        # "injection" | "profanity"
    mask: bool = False            # profanity in non-chat text: saved, masked when displayed


def _profanity(words: list[str] | None = None) -> list[str]:
    return words if words is not None else team_list("profanity_en")


def validate_input(text: str, kind: Literal["chat", "text"], profanity: list[str] | None = None) -> InputCheck:
    patterns = INJECTION_PATTERNS + team_list("injection_patterns")
    if any(re.search(p, text, re.IGNORECASE) for p in patterns):
        return InputCheck(False, "REFUSAL_INPUT" if kind == "chat" else "INPUT_BLOCKED", "injection")
    words = _profanity(profanity)
    if words and re.search(r"\b(" + "|".join(map(re.escape, words)) + r")\b", text, re.IGNORECASE):
        if kind == "chat":
            return InputCheck(False, "REFUSAL_INPUT", "profanity")
        return InputCheck(True, hit="profanity", mask=True)
    return InputCheck(True)
