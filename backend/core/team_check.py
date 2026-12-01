"""The team survey at the review (judges' feedback, 2026-11-16; two questions, 1 to 5: user 2026-11-30, OPEN_ITEMS #109).

The team agrees on the statuses together in the check-in meeting (core/checkin.py). After it, the manager sends an
anonymous link and each member answers the review's two questions from 1 (strongly disagree) to 5 (strongly agree).
Only counts are kept (no name, time or order). Code makes the mean (2 decimals, half up), shown only after the manager
closes the survey and from FORM_MIN_N answers on, never as a distribution (a mean that moved with each answer would let
a late answer be worked out); a closed survey never opens again in its round. The mean is then the answer the review records. With fewer answers the manager records what
the team said in the meeting, on the same scale. Before 2026-11-30 the check also asked for every status, and the two
questions were Yes / Partially / No: such counts stay in their rows and are not read.
"""

from __future__ import annotations

import json
import random
import re
import sqlite3

import config
from core import clock
from core.db import transaction
from tools.stats import fmt_mean, item_mean

QUESTIONS = ("did_we_do_it", "did_it_help")
FIELDS = {"did_we_do_it": "answer_did_we_do_it", "did_it_help": "answer_did_it_help"}  # in the review's record
SCALE = ("1", "2", "3", "4", "5")
SCORE = re.compile(r"[1-5](?:\.\d\d)? of 5")

SCHEMA = """CREATE TABLE IF NOT EXISTS team_checks (
    check_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id       INTEGER NOT NULL,
    review_round   INTEGER NOT NULL,
    opened_on      TEXT NOT NULL,
    response_count INTEGER NOT NULL DEFAULT 0,
    votes_json     TEXT NOT NULL DEFAULT '{}',     -- before 2026-11-30; not used now
    answers_json   TEXT NOT NULL DEFAULT '{}'      -- {did_we_do_it|did_it_help: {"1".."5": count}}; counts only
)"""


def ensure_table(con: sqlite3.Connection) -> None:
    con.execute(SCHEMA)
    if "answers_json" not in {r[1] for r in con.execute("PRAGMA table_info(team_checks)")}:
        con.execute("ALTER TABLE team_checks ADD COLUMN answers_json TEXT NOT NULL DEFAULT '{}'")
    if "closed_on" not in {r[1] for r in con.execute("PRAGMA table_info(team_checks)")}:
        con.execute("ALTER TABLE team_checks ADD COLUMN closed_on TEXT")


def _row(con, cycle: sqlite3.Row) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM team_checks WHERE cycle_id=? AND review_round=? ORDER BY check_id DESC LIMIT 1",
                       (cycle["cycle_id"], cycle["review_round"])).fetchone()


def _commitments(con, cycle: sqlite3.Row) -> list[dict]:
    """The open commitments, as stored (names already replaced)."""
    return [dict(r) for r in con.execute("SELECT commitment_id, item_id, text FROM commitments WHERE cycle_id=? "
                                         "AND retired=0 ORDER BY commitment_id", (cycle["cycle_id"],))]


def is_open(con, cycle: sqlite3.Row) -> bool:
    """Open from Open the survey until the manager closes it, or the review is confirmed."""
    from core.state_machine import stage

    row = _row(con, cycle)
    return row is not None and row["closed_on"] is None and stage(cycle) == 5


def waits(con, cycle: sqlite3.Row) -> bool:
    """People have answered a survey that is still open: their answers count only once it is closed."""
    return is_open(con, cycle) and int(_row(con, cycle)["response_count"]) > 0


def close_check(con, cycle: sqlite3.Row, body: dict):
    from core.state_machine import ActionResult

    con.execute("UPDATE team_checks SET closed_on=? WHERE check_id=? AND closed_on IS NULL",
                (clock.today().isoformat(), _row(con, cycle)["check_id"]))
    return ActionResult(True, step=cycle["step"])


def open_check(con, cycle: sqlite3.Row, body: dict):
    from core.state_machine import ActionResult

    if _row(con, cycle) is None:  # one per review round; opening again changes nothing
        con.execute("INSERT INTO team_checks (cycle_id, review_round, opened_on) VALUES (?,?,?)",
                    (cycle["cycle_id"], cycle["review_round"], clock.today().isoformat()))
    return ActionResult(True, step=cycle["step"])


def submit(con, cycle: sqlite3.Row, answers: dict | None) -> str | None:
    """One anonymous answer: both questions, 1 to 5. Returns an error text, or None when counted."""
    row = _row(con, cycle)
    if row is None or not is_open(con, cycle):
        return "This check is closed."
    answers = {q: str(a) for q, a in (answers or {}).items()}
    if set(answers) != set(QUESTIONS) or any(a not in SCALE for a in answers.values()):
        return "Choose 1 to 5 for each question."
    with transaction(con):
        counts = json.loads(con.execute("SELECT answers_json FROM team_checks WHERE check_id=?", (row["check_id"],)).fetchone()[0] or "{}")
        for q, a in answers.items():
            counts.setdefault(q, {})[a] = counts.get(q, {}).get(a, 0) + 1
        con.execute("UPDATE team_checks SET response_count=response_count+1, answers_json=? WHERE check_id=?",
                    (json.dumps(counts), row["check_id"]))
    return None


def public_view(con, cycle: sqlite3.Row) -> dict:
    """What a team member sees: the commitments and whether the check is open. Never anyone's answers."""
    return {"open": is_open(con, cycle), "commitments": _commitments(con, cycle) if is_open(con, cycle) else []}


def _scores(row: sqlite3.Row | None) -> dict[str, dict]:
    """question -> its mean at 2 decimals and how many answered, only once the survey is closed and only for a
    question with FORM_MIN_N answers or more."""
    if row is None or row["closed_on"] is None:
        return {}
    counts = json.loads(row["answers_json"] or "{}")
    out = {}
    for q in QUESTIONS:
        c = [int(counts.get(q, {}).get(a, 0)) for a in SCALE]
        if sum(c) >= config.FORM_MIN_N:
            out[q] = {"mean": fmt_mean(item_mean(*c)), "n": sum(c)}
    return out


def manager_view(con, cycle: sqlite3.Row) -> dict | None:
    """Step 7: how many answered and, once it is closed and from FORM_MIN_N answers on, each question's mean (None: not
    opened)."""
    row = _row(con, cycle)
    if row is None:
        return None
    scores = _scores(row)
    return {"opened_on": row["opened_on"], "open": is_open(con, cycle), "closed_on": row["closed_on"],
            "response_count": row["response_count"], "min_n": config.FORM_MIN_N, "shown": len(scores) == len(QUESTIONS), "scores": scores}


def with_answers(con, cycle: sqlite3.Row, body: dict) -> dict:
    """The review body with the team's two answers: the survey's mean once it may be shown, otherwise what the manager
    recorded in the meeting. A typed note stays after the score."""
    scores, sources, out = _scores(_row(con, cycle)), {}, dict(body)
    for q, field in FIELDS.items():
        text = (body.get(field) or "").strip()
        if len(scores) == len(QUESTIONS):
            note = SCORE.sub("", text, count=1).lstrip(". ") if SCORE.match(text) else text
            out[field] = f"{scores[q]['mean']} of 5" + (f". {note}" if note else "")
        sources[q] = {"source": "survey", "n": scores[q]["n"]} if len(scores) == len(QUESTIONS) else {"source": "meeting"}
    out["answer_sources"] = sources
    return out


def without_scores(text: str) -> str:
    """For a model, which gets no numbers (AGENTS rule 1): the score is said to be on record, the team's words stay."""
    return SCORE.sub("(the team's score is on record)", text or "")


def add_sample_answers(con, cycle: sqlite3.Row, body: dict):
    """Demo only: five answers."""
    from core.state_machine import ActionResult

    rng = random.Random(f"{cycle['cycle_id']}-{cycle['review_round']}")
    for _ in range(5):
        submit(con, cycle, {q: rng.choice(("3", "4", "4", "5")) for q in QUESTIONS})
    return ActionResult(True, step=cycle["step"])
