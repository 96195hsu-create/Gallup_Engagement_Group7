"""P1 gate: app.db builds from data/raw/ with team-level data only."""

import sqlite3


def test_counts_and_privacy(built_db):
    path, summary = built_db
    assert summary["teams"] == 38 and summary["team_survey"] == 114
    assert summary["below_min_n"] == 3  # MIN_N = 4: T020, T032, T035 in 2026 (8 team-years would be below n = 5)
    con = sqlite3.connect(path)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not tables & {"survey_responses", "employees", "manager_assignments"}
    cols = {c[1] for t in tables for c in con.execute(f"PRAGMA table_info({t})")}
    assert not cols & {"response_id", "employee_id", "manager_id", "age_band", "tenure_band"}
    # answer counts per item never exceed respondents
    bad = con.execute("SELECT COUNT(*) FROM item_counts i JOIN team_survey t USING (team_id, survey_id) "
                      "WHERE c1+c2+c3+c4+c5 > t.n_respondents").fetchone()[0]
    assert bad == 0
