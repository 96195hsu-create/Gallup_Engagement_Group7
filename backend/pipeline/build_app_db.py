"""Build data/app.db from the cleaned layer (Demo 0 task section 4.2 + cleaned layer v1.0).

ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.

    uv run python pipeline/build_app_db.py   (from backend/)

1. Runs the cleaned-layer pipeline (pipeline/run_all.py): raw -> cleaned -> star + agg -> checks. All cleaning
   rules live there, once.
2. Reads data/cleaned/engagement_clean.sqlite and writes the app's team-level database: answer counts c1..c5 per team,
   survey and item. No respondent or employee row, age band or tenure band is ever written to app.db.
Never reads data/raw/dev/. Rebuilding also resets the demo (cycles, drafts, records, chat).
"""

from __future__ import annotations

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
    con.executemany("INSERT INTO teams VALUES (?,?,?,?,?,?,?)", [
        (r["team_id"], r["team_name"], r["department_name"], r["department_type"], r["region"], config.DEMO_MANAGER,
         r["headcount"])
        for r in src.execute("SELECT t.*, (SELECT COUNT(*) FROM employees e WHERE e.team_id = t.team_id "
                             "AND e.active_status <> 'departed') AS headcount FROM dim_team t")])

    # Q12 items. Q00: the Gallup PDF / SPEC wording says "company" (dataset says "organization"); spec/OPEN_ITEMS.md
    rows = []
    for it in src.execute("SELECT * FROM q12_items"):
        item_id = "Q00" if it["item_id"] == "overall_satisfaction" else it["item_id"]
        text = it["item_text"].replace("your organization as", "your company as") if item_id == "Q00" else it["item_text"]
        rows.append((item_id, it["item_label"], LEVEL_KEY.get(it["hierarchy_level"]),
                     int(item_id in config.MANAGER_DRIVEN), text))
    con.executemany("INSERT INTO q12_items VALUES (?,?,?,?,?)", rows)

    # surveys (DEMO PROFILE: survey date = results_released)
    con.executemany("INSERT INTO surveys VALUES (?,?,?,?)", [
        (r["survey_period"], r["results_released"], r["fielding_start"], r["fielding_end"])
        for r in src.execute("SELECT * FROM dim_survey_period")])

    periods = src.execute("SELECT * FROM fact_team_period").fetchall()
    con.executemany("INSERT INTO team_survey VALUES (?,?,?,?)",
                    [(p["team_id"], p["survey_period"], p["eligible_count"], p["response_count"]) for p in periods])

    # answer counts c1..c5: Q01-Q12 from fact_survey_answer, Q00 from fact_survey_response.overall_satisfaction
    counts: dict[tuple[str, str, str], list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in src.execute("SELECT team_id, survey_period, item_id, score, COUNT(*) AS n FROM fact_survey_answer "
                         "GROUP BY 1, 2, 3, 4 UNION ALL SELECT team_id, survey_period, 'Q00', CAST(overall_satisfaction "
                         "AS INTEGER), COUNT(*) FROM fact_survey_response WHERE overall_satisfaction IS NOT NULL GROUP BY 1, 2, 4"):
        counts[(r[0], r[1], r[2])][r[3] - 1] += r[4]
    con.executemany("INSERT INTO item_counts VALUES (?,?,?,?,?,?,?,?)",
                    [(t, s, i, *c) for (t, s, i), c in sorted(counts.items())])

    # Synthetic Benchmark (task 03 section 2): per survey and item, cross-team distribution of the means of teams
    # with n >= MIN_N. Uses the app's MIN_N (4), not the cleaned layer's is_reportable flag (n >= 5).
    reportable = {(p["team_id"], p["survey_period"]) for p in periods if p["response_count"] >= config.MIN_N}
    pct_rows = []
    for (survey_id,) in src.execute("SELECT survey_period FROM dim_survey_period"):
        team_means: dict[str, dict] = defaultdict(dict)
        for (t, s, i), c in counts.items():
            if s == survey_id and (t, s) in reportable:
                team_means[t][i] = item_mean(*c)
        for item_id in (*config.ITEM_IDS, "OVERALL"):
            means = [overall_mean(m) if item_id == "OVERALL" else m.get(item_id) for m in team_means.values()]
            decs = [to_decimal(m) for m in means if m is not None]
            pct_rows += [(item_id, survey_id, str(m), p) for m, p in sorted(empirical_percentiles(decs).items())]
    con.executemany("INSERT INTO percentile_table VALUES (?,?,?,?)", pct_rows)

    # KPIs (DEMO PROFILE: annual windows)
    con.executemany("INSERT OR IGNORE INTO kpi_periods VALUES (?,?,?)",
                    [(p["survey_period"], p["measured_from"], p["measured_to"]) for p in periods if p["measured_to"]])
    con.executemany("INSERT INTO kpi_values VALUES (?,?,?,?)", [
        (p["team_id"], p["survey_period"], m, str(Decimal(str(p[m]))))
        for p in periods for m in config.KPIS if p[m] is not None])

    # past actions, follow-ups and decisions (already clean)
    con.executemany("INSERT INTO hist_actions VALUES (?,?,?,?,?,?,?,?,?,?)", src.execute(
        "SELECT action_id, team_id, issue_focus, action_type, action_title, owner, due_date, status, expected_outcome, "
        "created_at FROM management_actions").fetchall())
    con.executemany("INSERT INTO hist_followups VALUES (?,?,?,?,?)", src.execute(
        "SELECT followup_id, action_id, followup_date, outcome_status, qualitative_feedback FROM action_followups").fetchall())
    con.executemany("INSERT INTO hist_decisions VALUES (?,?,?,?,?,?,?,?,?)", src.execute(
        "SELECT decision_id, team_id, action_id, decision_date, issue_focus, summary, intervention, outcome_assessment, "
        "notes FROM decision_history").fetchall())

    con.commit()
    summary = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in (
        "teams", "surveys", "team_survey", "item_counts", "percentile_table", "kpi_values",
        "hist_actions", "hist_followups", "hist_decisions")}
    summary["below_min_n"] = con.execute("SELECT COUNT(*) FROM team_survey WHERE n_respondents < ?",
                                         (config.MIN_N,)).fetchone()[0]
    con.close()
    src.close()
    return summary


if __name__ == "__main__":
    result = build()
    print("Built", config.APP_DB.relative_to(config.REPO), "from the cleaned layer (synthetic demo data)")
    for key, value in result.items():
        print(f"  {key:18} {value}")
