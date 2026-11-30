"""The team check at the review (judges' feedback, 2026-11-16): the team's own say on each commitment.

Without it, "the team confirms each status" was the manager ticking boxes alone. Now the manager opens an anonymous
link at step 7; each team member marks every open commitment done, in progress or not started. Only counts are kept
(no name, time or order), and the counts are shown only from FORM_MIN_N answers on, like the step 4 form. Step 7
shows the team's majority next to the status the manager records and flags a difference. The record still holds the
status the manager confirms with the team, with the team's counts beside it.

The team also answers the review's two questions anonymously (owner decision 2026-11-23): "Did we do what we said?"
and "Did it make a difference?", Yes / Partially / No. Counts only, shown from FORM_MIN_N on; step 7 preselects the
majority for the manager to confirm or change.
"""

from __future__ import annotations

import json
import random
import sqlite3

import config
from core import clock
from core.db import transaction

STATUSES = ("not_started", "in_progress", "done")
QUESTIONS = ("did_we_do_it", "did_it_help")
ANSWERS = ("Yes", "Partially", "No")  # a tie goes to the less positive answer

SCHEMA = """CREATE TABLE IF NOT EXISTS team_checks (
    check_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id       INTEGER NOT NULL,
    review_round   INTEGER NOT NULL,
    opened_on      TEXT NOT NULL,
    response_count INTEGER NOT NULL DEFAULT 0,
    votes_json     TEXT NOT NULL DEFAULT '{}',     -- {commitment_id: {status: count}}; counts only
    answers_json   TEXT NOT NULL DEFAULT '{}'      -- {did_we_do_it|did_it_help: {Yes|Partially|No: count}}; counts only
)"""


def ensure_table(con: sqlite3.Connection) -> None:
    con.execute(SCHEMA)
    if "answers_json" not in {r[1] for r in con.execute("PRAGMA table_info(team_checks)")}:
        con.execute("ALTER TABLE team_checks ADD COLUMN answers_json TEXT NOT NULL DEFAULT '{}'")


def _row(con, cycle: sqlite3.Row) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM team_checks WHERE cycle_id=? AND review_round=? ORDER BY check_id DESC LIMIT 1",
                       (cycle["cycle_id"], cycle["review_round"])).fetchone()


def _commitments(con, cycle: sqlite3.Row) -> list[dict]:
    """The open commitments, as stored (names already replaced)."""
    return [dict(r) for r in con.execute("SELECT commitment_id, item_id, text FROM commitments WHERE cycle_id=? "
                                         "AND retired=0 ORDER BY commitment_id", (cycle["cycle_id"],))]


def is_open(con, cycle: sqlite3.Row) -> bool:
    """Open from Open the team check until the review is confirmed."""
    from core.state_machine import stage

    return _row(con, cycle) is not None and stage(cycle) == 5


def open_check(con, cycle: sqlite3.Row, body: dict):
    from core.state_machine import ActionResult

    if _row(con, cycle) is None:  # one per review round; opening again changes nothing
        con.execute("INSERT INTO team_checks (cycle_id, review_round, opened_on) VALUES (?,?,?)",
                    (cycle["cycle_id"], cycle["review_round"], clock.today().isoformat()))
    return ActionResult(True, step=cycle["step"])


def submit(con, cycle: sqlite3.Row, statuses: dict, answers: dict | None = None) -> str | None:
    """One anonymous answer: a status for every open commitment, and optionally the two review answers.
    Returns an error text, or None when counted."""
    row = _row(con, cycle)
    if row is None or not is_open(con, cycle):
        return "This check is closed."
    ids = {str(c["commitment_id"]) for c in _commitments(con, cycle)}
    if set(statuses) != ids or any(v not in STATUSES for v in statuses.values()):
        return "Choose a status for every commitment."
    answers = answers or {}
    if set(answers) - set(QUESTIONS) or any(v not in ANSWERS for v in answers.values()):
        return "Choose Yes, Partially or No for each question."
    with transaction(con):
        votes = json.loads(row["votes_json"])
        for cid, status in statuses.items():
            votes.setdefault(cid, {})[status] = votes.get(cid, {}).get(status, 0) + 1
        counts = json.loads(row["answers_json"] or "{}")
        for q, a in answers.items():
            counts.setdefault(q, {})[a] = counts.get(q, {}).get(a, 0) + 1
        con.execute("UPDATE team_checks SET response_count=response_count+1, votes_json=?, answers_json=? WHERE check_id=?",
                    (json.dumps(votes), json.dumps(counts), row["check_id"]))
    return None


def public_view(con, cycle: sqlite3.Row) -> dict:
    """What a team member sees: the commitments and whether the check is open. Never anyone's answers."""
    return {"open": is_open(con, cycle), "commitments": _commitments(con, cycle) if is_open(con, cycle) else []}


def manager_view(con, cycle: sqlite3.Row) -> dict | None:
    """Step 7: the counts and each commitment's majority, from FORM_MIN_N answers on (None: not opened)."""
    row = _row(con, cycle)
    if row is None:
        return None
    shown = row["response_count"] >= config.FORM_MIN_N
    votes = json.loads(row["votes_json"]) if shown else {}
    majority = {cid: max(STATUSES, key=lambda s: (v.get(s, 0), STATUSES.index(s)))
                for cid, v in votes.items() if v}
    answers = json.loads(row["answers_json"] or "{}") if shown else {}
    answer_majority = {q: max(ANSWERS, key=lambda a: (v.get(a, 0), ANSWERS.index(a))) for q, v in answers.items() if v}
    return {"opened_on": row["opened_on"], "open": is_open(con, cycle), "response_count": row["response_count"],
            "min_n": config.FORM_MIN_N, "shown": shown, "votes": votes, "majority": majority,
            "answers": answers, "answer_majority": answer_majority}


def add_sample_answers(con, cycle: sqlite3.Row, body: dict):
    """Demo only: five answers that mostly agree with the tracked progress."""
    from core.state_machine import ActionResult

    rng = random.Random(f"{cycle['cycle_id']}-{cycle['review_round']}")
    progress = {str(r["commitment_id"]): r["progress"] for r in con.execute(
        "SELECT commitment_id, progress FROM commitments WHERE cycle_id=? AND retired=0", (cycle["cycle_id"],))}
    for _ in range(5):
        submit(con, cycle, {cid: p if rng.random() < 0.8 else rng.choice(STATUSES) for cid, p in progress.items()},
               {q: rng.choice(("Yes", "Partially", "Partially", "No")) for q in QUESTIONS})
    return ActionResult(True, step=cycle["step"])
