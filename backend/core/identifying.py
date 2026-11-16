"""Words in meeting notes that can point to one person, beyond names (judges' feedback, 2026-11-16).

Replacing listed names is not anonymity: in a team of 12, "the new hire", "the person on nights", a job title or "she"
says who it was. Before notes go to the model, step 5 lists these words so the manager can rewrite them or send
anyway, and the text the model receives is made general: such phrases become "a team member" and personal pronouns
become "they" / "them" / "their". The notes the manager typed are stored as they are, with names replaced.
"""

from __future__ import annotations

import re

# phrases that single out one person by tenure, shift, role, seniority or a personal trait
POINTERS = [
    r"\b(?:the|our|a|one)\s+(?:newest|new|newer)\s+(?:one|person|hire|starter|joiner|member|guy|girl|colleague|employee)\b",
    r"\b(?:the|our)\s+new\s+(?:analyst|agent|engineer|lead|rep|representative|nurse|developer|designer|assistant)\b",
    r"\bnew\s+hires?\b",
    r"\b(?:the\s+)?(?:person|one|guy|girl|colleague|member)\s+(?:on|from|who works?)\s+(?:the\s+)?"
    r"(?:night|nights|evening|weekend|early|late|day)\s*(?:shifts?)?\b",
    r"\b(?:the|our)\s+(?:night|evening|weekend|early|late)[- ]shift\s+(?:person|one|guy|girl|lead|worker|member)\b",
    r"\b(?:the|our)\s+(?:only|other|oldest|youngest|most senior|most junior)\s+"
    r"(?:one|person|woman|man|guy|girl|member|engineer|agent|analyst|lead)\b",
    r"\b(?:the|our)\s+(?:team lead|supervisor|intern|trainee|contractor|part-timer|temp|deputy|assistant manager|"
    r"senior (?:agent|analyst|engineer)|junior (?:agent|analyst|engineer))\b",
    r"\bsomeone who (?:just )?(?:joined|started|came back|returned)\b",
    r"\b(?:the\s+)?(?:person|one)\s+(?:who|that)\s+(?:just\s+)?(?:joined|started|came back|returned|was on leave)\b",
]
PRONOUNS = {"he": "they", "she": "they", "him": "them", "his": "their", "hers": "theirs", "himself": "themself",
            "herself": "themself"}
PRONOUN = re.compile(r"\b(?:he|she|him|his|hers|himself|herself)\b", re.IGNORECASE)
POINTER = re.compile("|".join(f"(?:{p})" for p in POINTERS), re.IGNORECASE)


def pointers_in(notes: str) -> list[str]:
    """The phrases (and pronouns) that may point to one person, in reading order, each once."""
    found: list[str] = []
    for m in sorted(list(POINTER.finditer(notes)) + list(PRONOUN.finditer(notes)), key=lambda m: m.start()):
        word = m.group(0)
        if word.lower() not in {f.lower() for f in found}:
            found.append(word)
    return found


def generalize(notes: str) -> str:
    """The notes as the model receives them: pointing phrases become "a team member", pronouns neutral."""
    def member(m: re.Match) -> str:
        start = not notes[:m.start()].strip() or notes[:m.start()].rstrip()[-1] in ".!?\n"
        return "A team member" if start else "a team member"

    text = POINTER.sub(member, notes)

    def neutral(m: re.Match) -> str:
        word = PRONOUNS[m.group(0).lower()]
        return word.capitalize() if m.group(0)[0].isupper() else word

    return PRONOUN.sub(neutral, text)
