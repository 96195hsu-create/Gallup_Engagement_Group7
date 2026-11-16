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


LEFT_OUT = "[left out]"


def leave_out_instructions(text: str) -> tuple[str, int]:
    """#85: meeting notes are never blocked (SPEC 9.1), but a sentence that looks like instructions to the assistant
    is replaced by LEFT_OUT in what the model receives: one such line made Azure's filter refuse the whole Organize
    notes call. Returns (text for the model, sentences left out)."""
    patterns = INJECTION_PATTERNS + team_list("injection_patterns")
    count = 0
    lines = []
    for line in text.split("\n"):
        parts = re.split(r"(?<=[.!?])\s+", line)
        kept = []
        for part in parts:
            if part.strip() and any(re.search(p, part, re.IGNORECASE) for p in patterns):
                kept.append(LEFT_OUT)
                count += 1
            else:
                kept.append(part)
        lines.append(" ".join(kept))
    return "\n".join(lines), count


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
