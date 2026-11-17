"""The meeting's question list (user request 2026-11-16).

One list the manager uses in the meeting: the team's chosen form questions, last time's follow-ups and the kit's
questions to explore, each with its source. Every question starts selected (user request 2026-11-17: until the
manager takes one out, all are asked); the manager selects, orders, marks a question asked and adds a short note. Each save is a
new `meeting_questions` draft (AGENTS rule 6); no model is called. Confirm meeting record keeps which were asked."""

from __future__ import annotations

import json
import re
import sqlite3

from core.team_members import all_names, replace_names

NOTE_MAX = 500
ITEM_LINE = re.compile(r"^Q\d{2}\s[^?]*$")


def _kit(con: sqlite3.Connection, cycle_id: int) -> dict:
    row = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1",
                      (cycle_id,)).fetchone()
    return json.loads(row["json"]) if row else {}


def candidates(kit: dict) -> list[dict]:
    """Every question the list may hold, default-ordered: the team's, then follow-ups, then the kit's own."""
    team = [{"text": q, "source": "team", "item_id": None} for q in kit.get("questions_from_team") or []]
    follow = [{"text": r["follow_up"]["text"], "source": "follow_up", "item_id": r.get("item_id")}
              for r in kit.get("last_time") or [] if r.get("follow_up") and r["follow_up"].get("text")]
    # a kit line that is only the Q12 item ("Q04 In the last seven days, ...") is not a question to ask
    ai = [{"text": q["text"], "source": "ai", "item_id": q.get("item_id")} for q in kit.get("questions_to_explore") or []
          if not ITEM_LINE.match(q["text"])]
    seen: set[str] = set()
    out = []
    for q in team + follow + ai:
        if q["text"] in seen:
            continue
        seen.add(q["text"])
        out.append({**q, "ask": True, "asked": False, "note": ""})
    return out


def current(con: sqlite3.Connection, cycle: sqlite3.Row) -> list[dict]:
    """The saved list in its saved order, then any candidate not in it, selected (a new kit question is asked
    until the manager takes it out)."""
    base = {q["text"]: q for q in candidates(_kit(con, cycle["cycle_id"]))}
    row = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='meeting_questions' ORDER BY version DESC LIMIT 1",
                      (cycle["cycle_id"],)).fetchone()
    if row is None:
        return list(base.values())
    saved = [q for q in json.loads(row["json"])["questions"] if q["text"] in base]
    texts = {q["text"] for q in saved}
    return [{**base[q["text"]], **q} for q in saved] + [q for t, q in base.items() if t not in texts]


def save(con: sqlite3.Connection, cycle: sqlite3.Row, questions: list[dict]) -> None:
    """Keep only questions the kit or the team gave (none invented here); notes have names replaced (AGENTS rule 20)."""
    from core.records import new_draft

    base = {q["text"]: q for q in candidates(_kit(con, cycle["cycle_id"]))}
    names = all_names(con, cycle["team_id"])
    seen: set[str] = set()
    kept = []
    for q in questions:
        text = q.get("text")
        if text not in base or text in seen:
            continue
        seen.add(text)
        kept.append({"text": text, "ask": bool(q.get("ask")), "asked": bool(q.get("asked")),
                     "note": replace_names(str(q.get("note") or "")[:NOTE_MAX], names)})
    new_draft(con, cycle["cycle_id"], "meeting_questions", "manager_edit", json.dumps({"questions": kept}), {})


def for_record(con: sqlite3.Connection, cycle: sqlite3.Row) -> list[dict]:
    """What the meeting record keeps: the ticked questions, in order, and whether each was asked (no notes: they go
    into the meeting notes)."""
    return [{"text": q["text"], "source": q["source"], "asked": q["asked"]} for q in current(con, cycle) if q["ask"]]
