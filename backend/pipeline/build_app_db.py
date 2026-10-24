"""Build data/app.db from the cleaned layer (Demo 0 task section 4.2 + cleaned layer v1.0).

ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.

    uv run python pipeline/build_app_db.py   (from backend/)

1. Runs the cleaned-layer pipeline (pipeline/run_all.py): raw -> cleaned -> star + agg -> checks. All cleaning
   rules live there, once.
2. Reads data/cleaned/engagement_clean.sqlite and writes the app's team-level database: answer counts c1..c5 per team,
   survey and item. No respondent or employee row, age band or tenure band is ever written to app.db.
3. Builds data/agent.db from the new app.db (pipeline/build_agent_db.py, SPEC 3.4).
Never reads data/raw/dev/. Rebuilding also resets the demo (cycles, drafts, records, chat).
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from pipeline import run_all  # noqa: E402
from tools.stats import empirical_percentiles, item_mean, overall_mean, to_decimal  # noqa: E402

SCHEMA = Path(__file__).with_name("app_schema.sql")
# "Why chosen" values recorded in the dataset's decision text: "(team 3.08 vs organization 3.47, from 53 responses)"
_SCORES = re.compile(r"\(team (\d+\.\d+) vs organization (\d+\.\d+)")
LEVEL_KEY = {"Basic Needs": "basic", "Individual": "individual", "Teamwork": "teamwork", "Growth": "growth"}


def build(db_path: Path = config.APP_DB, run_cleaning: bool = True) -> dict[str, int]:
    if run_cleaning:
        for line in run_all.main():  # every cleaned-layer check; any failure raises
            print("ok ", line)
    src = sqlite3.connect(run_all.CLEAN_DB)
    src.row_factory = sqlite3.Row

    for stale in (db_path, db_path.with_name(db_path.name + "-wal"), db_path.with_name(db_path.name + "-shm")):
        stale.unlink(missing_ok=True)  # an old WAL file would be replayed into the new database
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA journal_mode = WAL")  # readers never block the writer (persists in the file)
    con.executescript(SCHEMA.read_text())

    # teams: dim_team + current headcount (team-level count only)
    con.executemany("INSERT INTO teams VALUES (?,?,?,?,?,?)", [
        (r["team_id"], r["team_name"], r["headcount"], r["department_name"], r["department_type"], r["region"])
        for r in src.execute("SELECT t.*, (SELECT COUNT(*) FROM employees e WHERE e.team_id = t.team_id "
                             "AND e.active_status <> 'departed') AS headcount FROM dim_team t")])

    # Q12 items. Q00: the Gallup PDF / SPEC wording says "company" (dataset says "organization"); spec/OPEN_ITEMS.md
    rows = []
    for it in src.execute("SELECT * FROM q12_items"):
        item_id = "Q00" if it["item_id"] == "overall_satisfaction" else it["item_id"]
        text = it["item_text"].replace("your organization as", "your company as") if item_id == "Q00" else it["item_text"]
        rows.append((item_id, text, it["item_label"], LEVEL_KEY.get(it["hierarchy_level"]),
                     int(item_id in config.MANAGER_DRIVEN)))
    con.executemany("INSERT INTO items VALUES (?,?,?,?,?)", rows)

    # surveys (DEMO PROFILE: survey date = results_released)
    surveys = src.execute("SELECT * FROM dim_survey_period").fetchall()
    con.executemany("INSERT INTO surveys VALUES (?,?,?)",
                    [(r["survey_period"], r["survey_year"], r["results_released"]) for r in surveys])

    periods = src.execute("SELECT * FROM fact_team_period").fetchall()
    con.executemany("INSERT INTO team_survey VALUES (?,?,?,?)",
                    [(p["team_id"], p["survey_period"], p["response_count"], p["eligible_count"]) for p in periods])

    # answer counts c1..c5: Q01-Q12 from fact_survey_answer, Q00 from fact_survey_response.overall_satisfaction
    counts: dict[tuple[str, str, str], list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in src.execute("SELECT team_id, survey_period, item_id, score, COUNT(*) AS n FROM fact_survey_answer "
                         "GROUP BY 1, 2, 3, 4 UNION ALL SELECT team_id, survey_period, 'Q00', CAST(overall_satisfaction "
                         "AS INTEGER), COUNT(*) FROM fact_survey_response WHERE overall_satisfaction IS NOT NULL GROUP BY 1, 2, 4"):
        counts[(r[0], r[1], r[2])][r[3] - 1] += r[4]
    con.executemany("INSERT INTO item_counts VALUES (?,?,?,?,?,?,?,?)",
                    [(t, s, i, *c) for (t, s, i), c in sorted(counts.items())])

    # Synthetic Benchmark (task 03 section 2): per survey and item, cross-team distribution of the means of teams
    # with RESPONDENTS >= MIN_N (team decision 2026-10-22, OPEN_ITEMS #30), not the cleaned layer's flag (n >= 5).
    reportable = {(p["team_id"], p["survey_period"]) for p in periods if p["response_count"] >= config.MIN_N}
    rows = []
    for (survey_id,) in src.execute("SELECT survey_period FROM dim_survey_period"):
        team_means: dict[str, dict] = defaultdict(dict)
        for (t, s, i), c in counts.items():
            if s == survey_id and (t, s) in reportable:
                team_means[t][i] = item_mean(*c)
        for item_id in (*config.ITEM_IDS, "OVERALL"):
            means = {t: to_decimal(overall_mean(m) if item_id == "OVERALL" else m.get(item_id))
                     for t, m in team_means.items()}
            pct = empirical_percentiles([m for m in means.values() if m is not None])
            rows += [(survey_id, item_id, t, pct[m]) for t, m in sorted(means.items()) if m is not None]
    con.executemany("INSERT INTO benchmarks VALUES (?,?,?,?)", rows)

    # KPIs: one business year per survey, available on that year's survey date (SPEC 2.2)
    year = {r["survey_period"]: r["survey_year"] for r in surveys}
    con.executemany("INSERT INTO business_years VALUES (?,?)",
                    [(r["survey_year"], r["results_released"]) for r in surveys])
    con.executemany("INSERT INTO kpi_values VALUES (?,?,?,?)", [
        (p["team_id"], year[p["survey_period"]], m, str(Decimal(str(p[m]))))
        for p in periods for m in config.KPIS if p[m] is not None])

    # earlier actions: one row per dataset decision, with its logged action and follow-ups (already clean)
    followups = defaultdict(list)
    for f in src.execute("SELECT * FROM action_followups ORDER BY followup_date, followup_id"):
        followups[f["action_id"]].append({"date": f["followup_date"], "outcome_label": f["outcome_status"],
                                          "note": f["qualitative_feedback"]})
    rows = []
    for d in src.execute("SELECT d.*, a.owner, a.due_date, a.status FROM decision_history d "
                         "LEFT JOIN management_actions a USING (action_id) ORDER BY d.decision_id"):
        score = _SCORES.search(d["summary"])
        rows.append((d["decision_id"], d["team_id"], d["issue_focus"], d["decision_date"], d["intervention"], d["owner"],
                     d["due_date"], d["status"], d["outcome_assessment"], json.dumps(followups.get(d["action_id"], [])),
                     score and score[1], score and score[2], d["summary"], d["notes"]))
    con.executemany("INSERT INTO earlier_actions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)

    con.commit()
    summary = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in (
        "teams", "surveys", "team_survey", "item_counts", "benchmarks", "kpi_values", "earlier_actions")}
    summary["below_min_n"] = con.execute("SELECT COUNT(*) FROM team_survey WHERE n_respondents < ?",
                                         (config.MIN_N,)).fetchone()[0]
    con.close()
    src.close()
    return summary


if __name__ == "__main__":
    from pipeline import build_agent_db

    result = build()
    print("Built", config.APP_DB.relative_to(config.REPO), "from the cleaned layer (synthetic demo data)")
    for key, value in result.items():
        print(f"  {key:18} {value}")
    result = build_agent_db.build()
    print("Built", config.AGENT_DB.relative_to(config.REPO), "(read-only, for the agents' tools)")
    for key, value in result.items():
        print(f"  {key:18} {value}")
