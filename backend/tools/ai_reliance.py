"""Over-reliance, the part code can measure (OPEN_ITEMS #110): what became of each AI suggestion once the manager
confirmed. Read-only, counts across teams; never a text, a team or a person.

A suggestion is kept (word for word), edited (the confirmed text still mostly says it) or removed. Compared:
- the kit's questions with the questions the manager ticked to ask;
- the notes draft's key points and actions with the confirmed meeting record;
- the review summary with the confirmed review.
A plan confirmed with nothing changed counts in `untouched`. Kept is not wrong by itself: the AI may be right, so there is
no target. What a person believes or reads aloud is seen only in the user tests (`evals/user_test_kit.md`).
"""

from __future__ import annotations

import csv
import json
import re
import sqlite3
from difflib import SequenceMatcher

import config
from tools.product_kpis import _rate

PARTS = ("Questions to ask", "Key points", "Actions", "Review summary")


def _plain(text: str) -> str:
    return re.sub(r"\W+", " ", text or "").strip().lower()


def outcomes(suggested: list[str], final: list[str]) -> list[str]:
    """One of kept / edited / removed per suggestion; a final text answers at most one suggestion."""
    left = [_plain(t) for t in final]
    texts = [t for t in map(_plain, suggested) if t]
    out: list[str | None] = [None] * len(texts)
    for i, t in enumerate(texts):
        if t in left:
            left.remove(t)
            out[i] = "kept"
    for i, t in enumerate(texts):
        if out[i] is None:
            best = max(left, key=lambda f: SequenceMatcher(None, t, f).ratio(), default=None)
            if best is not None and SequenceMatcher(None, t, best).ratio() >= config.RELIANCE_EDITED_RATIO:
                left.remove(best)
                out[i] = "edited"
            else:
                out[i] = "removed"
    return out


def _latest_model(con, cycle_id: int, kind: str, rnd: int | None = None) -> dict | None:
    row = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind=? AND source='model' AND review_round IS ? "
                      "ORDER BY draft_id DESC LIMIT 1", (cycle_id, kind, rnd)).fetchone()
    return json.loads(row["json"]) if row else None


def _texts(rows) -> list[str]:
    return [r if isinstance(r, str) else r.get("text") or "" for r in rows or []]


def _user_tests() -> int:
    """How many people a user test has watched (evals/results/observations.csv)."""
    path = config.REPO / "backend" / "evals" / "results" / "observations.csv"
    if not path.exists():
        return 0
    with path.open(newline="", encoding="utf-8") as f:
        return len({r["participant"] for r in csv.DictReader(f) if r.get("participant")})


def compute_ai_reliance(con: sqlite3.Connection) -> dict:
    counts = {p: {"kept": 0, "edited": 0, "removed": 0} for p in PARTS}
    confirmed = untouched = 0
    for rec in con.execute("SELECT r.* FROM records r JOIN cycles c USING (cycle_id) WHERE r.kind IN ('meeting', 'review') "
                           "AND r.replaced_by IS NULL AND c.deleted_on IS NULL"):
        final, cid = json.loads(rec["json"]), rec["cycle_id"]
        if rec["kind"] == "meeting":
            kit, notes = _latest_model(con, cid, "kit") or {}, _latest_model(con, cid, "meeting_draft") or {}
            found = {"Questions to ask": outcomes(_texts(kit.get("questions_to_explore")), _texts(final.get("questions"))),
                     "Key points": outcomes(_texts((notes.get("extraction") or {}).get("key_points")), _texts(final.get("key_points"))),
                     "Actions": outcomes(_texts(notes.get("commitments")), _texts(final.get("commitments")))}
        else:
            draft = _latest_model(con, cid, "review_draft", final.get("review_round")) or {}
            found = {"Review summary": outcomes([draft.get("summary_text") or ""], [final.get("summary_text") or ""])}
        for part, results in found.items():
            for r in results:
                counts[part][r] += 1
        results = [r for part in found.values() for r in part]
        if results:
            confirmed += 1
            untouched += set(results) == {"kept"}
    return {"parts": [{"name": p, **c, "total": sum(c.values()), "kept_rate": _rate(c["kept"], sum(c.values()))["rate"]}
                      for p, c in counts.items()],
            "kept": _rate(sum(c["kept"] for c in counts.values()), sum(sum(c.values()) for c in counts.values())),
            "untouched": _rate(untouched, confirmed), "user_tests": _user_tests()}
