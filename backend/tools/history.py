"""read_decision_history (SPEC 3.3): the session team's confirmed records, newest cycle first.

Only current record versions (replaced_by IS NULL). In text returned to a model, every
placeholder and every frozen number is replaced by "[number]".
"""

from __future__ import annotations

import json
import re
import sqlite3

from pydantic import BaseModel

import config

PLACEHOLDER = re.compile(r"\{\{[^}]+\}\}")


class HistoryEntry(BaseModel):
    cycle_id: int
    goals: list[str]
    chosen_items: list[str]
    commitments: list[dict]
    review_summaries: list[str]
    team_feedback: list[str]


def _mask(text: str, frozen: dict[str, str]) -> str:
    text = PLACEHOLDER.sub("[number]", text)
    for value in sorted(frozen.values(), key=len, reverse=True):
        if value and any(ch.isdigit() for ch in value):
            text = text.replace(value, "[number]")
    return text


def read_decision_history(con: sqlite3.Connection, team_id: str, item_id: str | None = None) -> list[HistoryEntry]:
    entries = []
    for c in con.execute("SELECT cycle_id FROM cycles WHERE team_id=? AND deleted_on IS NULL ORDER BY cycle_id DESC", (team_id,)):
        cid = c["cycle_id"]
        records = con.execute("SELECT kind, json, frozen_values_json FROM records WHERE cycle_id=? AND replaced_by IS NULL "
                              "ORDER BY record_id", (cid,)).fetchall()
        meeting = next((json.loads(r["json"]) for r in records if r["kind"] == "meeting"), None)
        chosen = meeting.get("chosen_items", []) if meeting else []
        if item_id and item_id not in chosen:
            continue
        goals = [config.KPIS[g["metric_id"]][0] for g in con.execute(
            "SELECT metric_id FROM goals WHERE cycle_id=? ORDER BY goal_id", (cid,))]
        commitments = [{"text": r["text"], "status": r["status"]} for r in con.execute(
            "SELECT text, status FROM commitments WHERE cycle_id=? AND retired=0", (cid,))]
        summaries, feedback = [], []
        for r in records:
            if r["kind"] != "review":
                continue
            review, frozen = json.loads(r["json"]), json.loads(r["frozen_values_json"] or "{}")
            if review.get("summary_text"):
                summaries.append(_mask(review["summary_text"], frozen))
            from core.team_check import without_scores  # a model gets no numbers

            feedback += [_mask(without_scores(review.get(k) or ""), frozen) for k in ("answer_did_we_do_it", "answer_did_it_help")]
        entries.append(HistoryEntry(cycle_id=cid, goals=goals, chosen_items=chosen, commitments=commitments,
                                    review_summaries=summaries, team_feedback=[f for f in feedback if f]))
    return entries
