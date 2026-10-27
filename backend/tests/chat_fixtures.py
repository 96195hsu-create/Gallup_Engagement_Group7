"""Small hand-made agent.db files for the chat tests (synthetic values; not the real dataset).

`make_agent_db(path, schema="pipeline")` uses the pipeline's column names (data handbook 8);
`schema="legacy"` uses the older app build (pipeline/build_agent_db.py) so both mappings are tested.
Team T006 is the session team; T999 is another team whose rows must never appear.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

# (item, level, short, mean, change, is_decline, percentile, answers, r_mean, r_pct, combined, role) for 2026, team T006
ROWS_2026 = [
    ("Q00", None, "Overall satisfaction", 3.95, 0.05, 0, 70, 55, None, None, None, None),
    ("Q01", "basic", "Know what is expected", 4.10, 0.02, 0, 60, 55, 4, 6, 5, None),
    ("Q02", "basic", "Materials and equipment", 3.8412, -0.1823, 1, 37, 55, 10, 11, 10.5, "opportunity"),
    ("Q03", "individual", "Opportunity to do best", 4.05, 0.01, 0, 60, 55, 5, 5, 5, None),
    ("Q04", "individual", "Recognition", 3.98, 0.00, 0, 55, 55, 7, 7, 7, None),
    ("Q05", "individual", "Someone cares", 4.15, 0.03, 0, 65, 55, 3, 4, 3.5, None),
    ("Q06", "individual", "Development encouraged", 3.90, -0.02, 0, 50, 55, 9, 9, 9, None),
    ("Q07", "teamwork", "Opinions count", 2.7731, -0.3105, 1, 23, 55, 12, 12, 12, "opportunity"),
    ("Q08", "teamwork", "Mission or purpose", 4.00, 0.01, 0, 58, 55, 6, 8, 7, None),
    ("Q09", "teamwork", "Quality work", 3.95, 0.00, 0, 52, 55, 8, 10, 9, None),
    ("Q10", "teamwork", "Best friend", 3.85, 0.04, 0, 83, 55, 11, 2.5, 6.75, None),
    ("Q11", "growth", "Talked about progress", 4.20, 0.05, 0, 63, 55, 2, 5.5, 3.75, None),
    ("Q12", "growth", "Opportunities to learn", 4.2611, 0.10, 0, 83, 55, 1, 2.5, 1.75, "strength"),
]


def make_agent_db(path: Path, schema: str = "pipeline") -> Path:
    if Path(path).exists():  # one file per test directory; reuse it
        return path
    con = sqlite3.connect(path)
    if schema == "pipeline":
        con.executescript("""
        CREATE TABLE item_scores (team_id TEXT, year INTEGER, item_id TEXT, level TEXT, short_name TEXT, mean REAL,
          change REAL, is_decline INTEGER, percentile INTEGER, answers INTEGER, mean_rank REAL, percentile_rank REAL,
          combined_rank REAL, card_role TEXT);
        CREATE TABLE level_scores (team_id TEXT, year INTEGER, level TEXT, mean REAL, change REAL);
        CREATE TABLE overall (team_id TEXT, year INTEGER, grand_mean REAL, change REAL, percentile INTEGER,
          respondents INTEGER, response_rate REAL);
        CREATE TABLE business_kpis (team_id TEXT, year INTEGER, kpi_name TEXT, value REAL, unit TEXT, change REAL,
          direction TEXT);
        CREATE TABLE commitments (team_id TEXT, cycle_no INTEGER, item_id TEXT, action_text TEXT, status TEXT,
          due_date TEXT, is_assigned INTEGER);
        CREATE TABLE history (team_id TEXT, cycle_no INTEGER, item_id TEXT, what_was_done TEXT, decision_month TEXT,
          outcome_label TEXT);
        """)
        con.executemany("INSERT INTO item_scores VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [("T006", 2026, *r) for r in ROWS_2026] +
                        [("T006", 2025, "Q07", "teamwork", "Opinions count", 3.0836, -0.11, 0, 30, 50, 12, 11, 11.5,
                          "opportunity")] +
                        [("T999", 2026, "Q07", "teamwork", "Opinions count", 4.9, 0.5, 0, 99, 9, 1, 1, 1, "strength")])
        con.executemany("INSERT INTO level_scores VALUES (?,?,?,?,?)",
                        [("T006", 2026, "basic", 3.97, -0.08), ("T006", 2026, "teamwork", 3.6431, -0.07),
                         ("T999", 2026, "teamwork", 4.8, 0.1)])
        con.execute("INSERT INTO overall VALUES ('T006', 2026, 3.9312, 0.1105, 71, 55, 0.8088)")
        con.executemany("INSERT INTO business_kpis VALUES (?,?,?,?,?,?,?)",
                        [("T006", 2025, "Productivity", 0.973, "%", None, "higher"),
                         ("T006", 2026, "Productivity", 0.957, "%", -0.016, "higher")])
        con.executemany("INSERT INTO commitments VALUES (?,?,?,?,?,?,?)",
                        [("T006", 1, "Q07", "Hold a weekly check-in", "in_progress", "2026-10-21", 1),
                         ("T006", 1, "Q02", "Simplify the request form", "not_started", "2026-10-28", 0)])
        con.execute("INSERT INTO history VALUES ('T006', NULL, 'Q07', 'Started a monthly team forum', '2025-03', "
                    "'unclear')")
    else:
        con.executescript("""
        CREATE TABLE item_scores (team_id TEXT, year INTEGER, item_id TEXT, level TEXT, short_name TEXT, mean REAL,
          change_vs_prev REAL, percentile INTEGER, respondents INTEGER, mean_rank REAL, percentile_rank REAL,
          combined_rank REAL, picked_this_cycle TEXT);
        CREATE TABLE level_scores (team_id TEXT, year INTEGER, level TEXT, mean REAL);
        CREATE TABLE overall (team_id TEXT, year INTEGER, overall_mean REAL, overall_percentile INTEGER,
          respondents INTEGER, response_rate REAL);
        CREATE TABLE kpis (team_id TEXT, year INTEGER, metric TEXT, value REAL, direction TEXT);
        CREATE TABLE commitments (team_id TEXT, cycle INTEGER, item_id TEXT, action_text TEXT, status TEXT,
          due_date TEXT, assigned TEXT);
        CREATE TABLE history (team_id TEXT, cycle INTEGER, item_id TEXT, decision_summary TEXT, date TEXT,
          follow_up_label TEXT);
        """)
        con.executemany("INSERT INTO item_scores VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [("T006", 2026, r[0], r[1], r[2], r[3], r[4], r[6], r[7], r[8], r[9], r[10], r[11])
                         for r in ROWS_2026])
        con.execute("INSERT INTO overall VALUES ('T006', 2026, 3.9312, 71, 55, 0.8088)")
        con.execute("INSERT INTO kpis VALUES ('T006', 2026, 'turnover_rate', 0.12, 'lower_is_better')")
        con.execute("INSERT INTO commitments VALUES ('T006', 1, 'Q07', 'Hold a weekly check-in', 'done', "
                    "'2026-10-21', 'yes')")
        con.execute("INSERT INTO history VALUES ('T006', NULL, 'Q07', 'Started a forum', '2025-03', NULL)")
    con.commit()
    con.close()
    return path


def passages(query=None, item_id=None, level=None, doc=None, k=3):
    """Stand-in for rag.retriever.search."""
    data = [{"chunk_id": "d03-p2-1", "doc": "d03", "title": "State of the Team Conversation Outline",
             "page_or_section": 2, "text": "Ask the team what would help them share ideas.", "score": 3.1},
            {"chunk_id": "d01-p1-1", "doc": "d01", "title": "Employee Engagement Hierarchy", "page_or_section": 1,
             "text": "Teamwork: do I belong here?", "score": 2.0},
            {"chunk_id": "d02-p3-2", "doc": "d02", "title": "Interpreting Your Engagement Results",
             "page_or_section": 3, "text": "Look at strengths first.", "score": 1.0},
            {"chunk_id": "d04-p1-1", "doc": "d04", "title": "Five Signs", "page_or_section": 1,
             "text": "Commitments are shared.", "score": 0.5}]
    return data[:k]
