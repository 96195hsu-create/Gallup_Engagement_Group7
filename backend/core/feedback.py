"""The manager's feedback on AI output: Good, Fine or Bad on a chat answer or an AI draft (2026-11-16).

Feedback is data about the AI, not a record of the team: it never changes a draft, a record or a step. It feeds two
things (`scripts/feedback_report.py`):
- Bad becomes a candidate item for the evaluation sets, so the same mistake is tested from then on;
- Good on a draft the manager kept is a candidate example for the prompts (names are already replaced);
- Fine is counted only (the output was usable, nothing to learn from it).

A chat answer is referred to by its `chat_turns.turn_id`; a draft by its kind, and the server takes the latest AI-made
draft of that kind in the team's active cycle. An optional note is checked like other typed text (SPEC 9.1) and stored
with listed names replaced (AGENTS rule 20).
"""

from __future__ import annotations

import sqlite3

from core import clock
from core.team_members import all_names, replace_names

DRAFT_KINDS = ("cards", "kit", "meeting_draft", "review_draft")
RATINGS = {1: "good", 0: "fine", -1: "bad"}
NOTE_MAX = 500

SCHEMA = """CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    team_id     TEXT NOT NULL,
    cycle_id    INTEGER,
    kind        TEXT NOT NULL CHECK (kind IN ('chat', 'cards', 'kit', 'meeting_draft', 'review_draft')),
    ref_id      INTEGER NOT NULL,          -- chat_turns.turn_id or drafts.draft_id
    rating      INTEGER NOT NULL CHECK (rating IN (-1, 0, 1)),   -- bad, fine, good
    note        TEXT                       -- names replaced
)"""


def ensure_table(con: sqlite3.Connection) -> None:
    """Create the table, or rebuild one from the first version of 2026-11-16 that allowed only -1 and 1."""
    old = con.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='feedback'").fetchone()
    if old and "-1, 0, 1" not in old[0]:
        con.execute("ALTER TABLE feedback RENAME TO feedback_v1")
        con.execute(SCHEMA)
        con.execute("INSERT INTO feedback SELECT * FROM feedback_v1")
        con.execute("DROP TABLE feedback_v1")
    else:
        con.execute(SCHEMA)


def save(con: sqlite3.Connection, team_id: str, kind: str, rating: int, ref_id: int | None = None,
         note: str | None = None) -> tuple[bool, str | None]:
    """(saved, message key when refused)."""
    from core.state_machine import active_cycle
    from guard.input import validate_input

    if rating not in RATINGS or kind not in ("chat", *DRAFT_KINDS):
        return False, "FEEDBACK_INVALID"
    cycle = active_cycle(con, team_id)
    if kind == "chat":
        row = con.execute("SELECT turn_id FROM chat_turns WHERE turn_id=? AND team_id=? AND role='assistant'",
                          (ref_id, team_id)).fetchone()
    else:
        row = con.execute("SELECT draft_id FROM drafts WHERE cycle_id=? AND kind=? AND source='model' "
                          "ORDER BY draft_id DESC LIMIT 1", (cycle["cycle_id"], kind)).fetchone()
    if row is None:
        return False, "FEEDBACK_INVALID"
    text = (note or "").strip()[:NOTE_MAX]
    if text:
        check = validate_input(text, "text")
        if not check.ok:
            return False, check.reply_key
        text = replace_names(text, all_names(con, team_id))
    con.execute("INSERT INTO feedback (ts, team_id, cycle_id, kind, ref_id, rating, note) VALUES (?,?,?,?,?,?,?)",
                (clock.today().isoformat(), team_id, cycle["cycle_id"], kind, row[0], rating, text or None))
    return True, None
