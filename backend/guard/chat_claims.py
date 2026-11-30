"""Two checks on what a chat answer says about a real number (OPEN_ITEMS #101, user decision 2026-11-30):

- the item: a mean, change or percentile that only belongs to other items must not be given to this one ("Q02 is
  2.77" when 2.77 is Q07's);
- the direction: a change is not called a rise when the tool says it fell, nor the reverse, and "fell from A to B"
  must fall.

Words, not arithmetic: the numbers come from the tools. When a sentence does not show which item a number goes with
("Q12, Q07 and Q02 are 4.26, 2.77 and 3.84"), only a number of none of the named items is a failure. Numbers that
also match an overall, level, KPI or calculated value are not tied to an item.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Iterable

from guard.chat_output import CHUNK_ID, DATE, ITEM_ID, LIST_MARKER, NUMBER, Value, _norm, display_forms

ITEM_FIELDS = {"mean", "change", "percentile"}
CHANGE_FIELDS = {"change", "kpi_change"}
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+|;\s+")
UP = r"rose|risen|rise|rises|increased|increase|up|gained|gain|climbed|grew|higher by"
DOWN = r"fell|fallen|fall|dropped|drop|decreased|decrease|declined|decline|down|lost|slipped"
WORD = rf"(?P<up>{UP}|improved|improvement)|(?P<down>{DOWN})"
MARK = r"[*_]{0,2}"
BEFORE = re.compile(rf"\b(?:{WORD})\s+(?:(?:by|of|about|points?)\s+)?{MARK}[-−+]?$", re.IGNORECASE)
AFTER = re.compile(rf"^{MARK}[\s-]+(?:points?[\s-]+)?(?:{WORD})\b(?!\s+(?:indicator|flag))(?!\s+(?:by\s+)?{MARK}\d)", re.IGNORECASE)
FROM_TO = re.compile(rf"\b(?:{WORD})\s+from\s+(?:the\s+)?{MARK}(?P<a>\d+(?:\.\d+)?)%?{MARK}[^.\d;]{{0,15}}?\s+to\s+(?:the\s+)?"
                     rf"{MARK}(?P<b>\d+(?:\.\d+)?)", re.IGNORECASE)
NOT = re.compile(r"(?:\bnot\b|\bno\b|\bnever\b|n['’]t\b)[^,;:]*$", re.IGNORECASE)
YEAR = re.compile(r"(?:19|20)\d\d")


def _blank(m: re.Match) -> str:
    return " " * len(m.group(0))


def _items(sentence: str, names: dict[str, str]) -> list[tuple[int, str]]:
    """(position, item) of every item named in the sentence, by id or by its short name as the app writes it."""
    found = [(m.start(), m.group(0)) for m in ITEM_ID.finditer(sentence)]
    for name, item in names.items():
        for m in re.finditer(rf"(?<!\w){re.escape(name)}(?!\w)", sentence):
            if not any(i == item and 0 <= m.start() - p <= 6 for p, i in found):  # "Q02 Materials …" is one mention
                found.append((m.start(), item))
    return sorted(found)


def _targets(items: list[tuple[int, str]], numbers: list[int]) -> list[set[str]]:
    """The items each number can be about."""
    order = sorted([(p, "I") for p, _ in items] + [(p, "N") for p in numbers])
    kinds = "".join(k for _, k in order)
    everyone = {i for _, i in items}
    out = []
    for p in numbers:
        if re.fullmatch(r"(?:IN+)+", kinds):  # "Q02 is 3.84 and Q07 is 2.77"
            out.append({[i for q, i in items if q < p][-1]})
        elif re.fullmatch(r"(?:N+I)+", kinds):  # "3.84 for Q02 and 2.77 for Q07"
            out.append({[i for q, i in items if q > p][0]})
        else:
            out.append(everyone)
    return out


def claim_failures(text: str, values: Iterable[Value], skip: set[str]) -> list[str]:
    known = [(v, display_forms(v.field, v.value)) for v in values]
    names = {v.name: v.item for v, _ in known if v.name and v.item}
    failures: list[str] = []
    for sentence in SENTENCE.split(text):
        items = _items(sentence, names)
        plain = sentence
        for pattern in (CHUNK_ID, LIST_MARKER, DATE, ITEM_ID):
            plain = pattern.sub(_blank, plain)
        found = []  # (match, the number, the tool values it matches)
        for m in NUMBER.finditer(plain):
            n = _norm(m.group(0))
            if n is None or n in skip or YEAR.fullmatch(n):
                continue
            matches = [v for v, forms in known if n in forms]
            if matches and ("." in n or re.search(r"(?:st|nd|rd|th)$", m.group(0))):
                found.append((m, n, matches))
        tied = [f for f in found if all(v.item and v.field in ITEM_FIELDS for v in f[2])]
        targets = _targets(items, [f[0].start() for f in tied]) if items else []
        about = {f[0].start(): t for f, t in zip(tied, targets)}
        for m, n, matches in tied:
            target = about.get(m.start())
            if target and not target & {v.item for v in matches}:
                failures.append(f"{n} is not a value of {' or '.join(sorted(target))}; the tools gave it for "
                                f"{', '.join(sorted({v.item for v in matches}))}")
        for m, n, matches in found:
            if not all(v.field in CHANGE_FIELDS for v in matches):
                continue
            own = [v for v in matches if v.item in (about.get(m.start()) or set())] or matches
            signs = {v.value > 0 for v in own if v.value}
            lead = plain[:m.start()]
            word = BEFORE.search(lead) or AFTER.search(plain[m.end():])
            if word and word.re is BEFORE and NOT.search(lead[:word.start()]):
                continue
            if word:
                up = bool(word.group("up"))
                if word.group("up") and word.group("up").lower().startswith("improve") \
                        and any(v.field == "kpi_change" for v in own):
                    continue  # for a KPI, better can mean lower
            elif m.group(0)[0] in "+-−":
                up = m.group(0)[0] == "+"
            else:
                continue
            if word and all(v.field == "change" and round(v.value, 2) == 0 for v in own):
                failures.append(f"a change of {n} is no change, not a rise or a fall")
            elif signs and up not in signs:
                failures.append(f"wrong direction: the tool's change of {n} is a {'fall' if up else 'rise'}, "
                                f"not a {'rise' if up else 'fall'}")
        for m in FROM_TO.finditer(plain):
            if YEAR.fullmatch(m["a"]) or NOT.search(plain[:m.start()]):
                continue
            word = (m["up"] or "").lower()
            if word.startswith("improve"):
                continue
            a, b = Decimal(m["a"]), Decimal(m["b"])
            if (m["up"] and a > b) or (m["down"] and a < b):
                failures.append(f"wrong direction: from {a} to {b} is not a {'rise' if m['up'] else 'fall'}")
    return list(dict.fromkeys(failures))
