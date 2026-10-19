"""Cleaned layer v1.0 checks (docs/data/cleaned_layer_v1.0.md). Any failure stops the run.

Does not read the answer key in data/raw/dev/, so the team package can run it too.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

# Expected counts for dataset v3.4 (cleaned layer doc, star schema and agg tables)
EXPECTED_ROWS = {
    "dim_team": 38, "dim_survey_period": 3, "dim_q12_item": 12, "dim_action": 100,
    "fact_survey_response": 3691, "fact_survey_answer": 43346, "fact_team_period": 114, "fact_action_followup": 138,
    "agg_team_item_means": 1368, "agg_team_hierarchy_means": 570, "agg_team_engagement_outcomes": 114,
    "agg_team_composition": 447,
}
EXPECTED_REPORTABLE = {"agg_team_item_means": 1272, "agg_team_hierarchy_means": 530}
EXPECTED_LOG = {"date": 222, "name": 509}
CLEANED_TABLES = ["organizations", "departments", "teams", "employees", "manager_assignments", "survey_periods",
                  "q12_items", "survey_participation", "survey_responses", "business_outcomes", "action_library",
                  "management_actions", "action_followups", "decision_history"]
PERSONAL_COLUMNS = {"employee_id", "manager_id", "response_id", "age_band", "tenure_band"}
SCORE_TABLES = ["team_item_means", "team_hierarchy_means"]


class CheckFailed(AssertionError):
    pass


def _check(ok: bool, what: str) -> None:
    if not ok:
        raise CheckFailed(what)


def run(clean_db: Path, agent_db: Path, raw_db: Path, log: list[dict]) -> list[str]:
    done: list[str] = []
    con = sqlite3.connect(clean_db)
    raw = sqlite3.connect(raw_db)

    for t in CLEANED_TABLES:
        n_clean, n_raw = (c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for c in (con, raw))
        _check(n_clean == n_raw, f"{t}: {n_clean} rows, raw has {n_raw}")
    done.append("cleaned row counts equal raw")

    _check(con.execute("PRAGMA foreign_key_check").fetchall() == [], "foreign_key_check is not empty")
    done.append("foreign keys hold")

    kinds = {k: sum(1 for e in log if e["kind"] == k) for k in EXPECTED_LOG}
    _check(kinds == EXPECTED_LOG, f"cleaning log {kinds}, expected {EXPECTED_LOG} (731 in total)")
    done.append("cleaning log 731 = 222 dates + 509 names")

    for t, n in EXPECTED_ROWS.items():
        got = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        _check(got == n, f"{t}: {got} rows, expected {n}")
    for t, n in EXPECTED_REPORTABLE.items():
        got = con.execute(f"SELECT COUNT(*) FROM {t} WHERE is_reportable = 1").fetchone()[0]
        _check(got == n, f"{t}: {got} reportable rows, expected {n}")
    done.append("dim / fact / agg row counts")

    agent = sqlite3.connect(agent_db)
    tables = [r[0] for r in agent.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    columns = {c[1] for t in tables for c in agent.execute(f"PRAGMA table_info({t})")}
    _check(not columns & PERSONAL_COLUMNS, f"agent database has personal columns {columns & PERSONAL_COLUMNS}")
    for t in SCORE_TABLES:
        low = agent.execute(f"SELECT MIN(n_respondents) FROM {t}").fetchone()[0]
        _check(low is not None and low >= 5, f"agent {t}: minimum n is {low}")
    _check(not {"employees", "survey_responses", "_dataset_metadata", "manager_assignments"} & set(tables),
           "agent database holds a forbidden table")
    done.append("agent database: no personal columns, minimum n >= 5")

    for db, sql in ((con, "SELECT value FROM _dataset_metadata WHERE key='data_type'"),
                    (agent, "SELECT value FROM _about WHERE key='data_type'")):
        _check("SYNTHETIC" in (db.execute(sql).fetchone() or [""])[0], "a database is missing its SYNTHETIC label")
    done.append("both databases labelled SYNTHETIC")
    return done
