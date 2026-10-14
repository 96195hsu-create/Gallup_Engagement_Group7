"""Build data/app.db from the raw synthetic dataset v3.4 (Demo 0 task, section 4.2).

ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.

- Reads every CSV with dtype=str; numbers become Decimal/Fraction, never float.
- Cleans the two known raw issues (mixed date formats, letter case) and checks the
  number of fixed values against Dataset/README.md.
- Aggregates survey_responses to team-level answer counts. No respondent or employee
  row, age band or tenure band is ever written to app.db.
- Never reads Dataset/dev/.

Usage:  uv run python data/build_app_db.py
"""

from __future__ import annotations

import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from tools.stats import empirical_percentiles, item_mean, overall_mean, to_decimal  # noqa: E402

RAW = config.DATASET_DIR / "data"
SCHEMA = Path(__file__).with_name("schema.sql")

OWNER_ROLES = ["Team manager", "Team lead", "Department head", "HR business partner", "L&D partner"]
LEVEL_KEY = {"Basic Needs": "basic", "Individual": "individual", "Teamwork": "teamwork", "Growth": "growth"}

# Expected fixes, from Dataset/README.md "Known raw-data issues"
EXPECTED_FIXES = {
    "management_actions.due_date": 15,
    "management_actions.created_at": 15,
    "action_followups.followup_date": 21,
    "decision_history.decision_date": 19,
    "management_actions.owner": 8,
}

fixes: Counter[str] = Counter()


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(RAW / rel, dtype=str, keep_default_na=False)


# ---------------------------------------------------------------- cleaning
def clean_date(value: str, column: str, with_time: bool = False) -> str | None:
    """Accept YYYY-MM-DD, YYYY/MM/DD, MM/DD/YYYY (month first). Anything else raises."""
    if value == "":
        return None
    date_part, _, time_part = value.partition(" ")
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            parsed = datetime.strptime(date_part, fmt).date().isoformat()
        except ValueError:
            continue
        if fmt != "%Y-%m-%d":
            fixes[column] += 1
        return f"{parsed} {time_part}" if with_time and time_part else parsed
    raise ValueError(f"{column}: unknown date format {value!r}")


def clean_owner(value: str) -> str:
    for role in OWNER_ROLES:
        if value.lower() == role.lower():
            if value != role:
                fixes["management_actions.owner"] += 1
            return role
    raise ValueError(f"management_actions.owner: unknown role {value!r}")


# ---------------------------------------------------------------- build
def build(db_path: Path = config.APP_DB) -> dict[str, int]:
    if not RAW.exists():
        raise SystemExit(f"Raw data not found at {RAW}. Unzip Dataset_v3.4.zip into Dataset/.")
    fixes.clear()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    for stale in (db_path, db_path.with_name(db_path.name + "-wal"), db_path.with_name(db_path.name + "-shm")):
        stale.unlink(missing_ok=True)  # an old WAL file would be replayed into the new database
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA journal_mode = WAL")  # readers never block the writer (persists in the file)
    con.executescript(SCHEMA.read_text())

    # teams (+ current headcount as a team-level count only)
    teams = read("org_hr/teams.csv")
    depts = read("org_hr/departments.csv").set_index("department_id")
    employees = read("org_hr/employees.csv")[["team_id", "active_status"]]  # no person-level columns kept
    headcount = employees[employees.active_status.isin(["active", "leave"])].groupby("team_id").size()
    con.executemany(
        "INSERT INTO teams VALUES (?,?,?,?,?,?,?)",
        [
            (t.team_id, t.team_name, depts.loc[t.department_id, "department_name"],
             depts.loc[t.department_id, "department_type"], t.region, config.DEMO_MANAGER,
             int(headcount.get(t.team_id, 0)))
            for t in teams.itertuples()
        ],
    )
    del employees

    # Q12 items. Q00: the Gallup PDF / SPEC wording says "company" (dataset says "organization").
    items = read("survey/q12_items.csv")
    rows = []
    for it in items.itertuples():
        item_id = "Q00" if it.item_id == "overall_satisfaction" else it.item_id
        text = it.item_text.replace("your organization as", "your company as") if item_id == "Q00" else it.item_text
        rows.append((item_id, it.item_label, LEVEL_KEY.get(it.hierarchy_level), int(item_id in config.MANAGER_DRIVEN), text))
    con.executemany("INSERT INTO q12_items VALUES (?,?,?,?,?)", rows)

    # surveys (DEMO PROFILE: survey date = results_released)
    periods = read("survey/survey_periods.csv")
    con.executemany(
        "INSERT INTO surveys VALUES (?,?,?,?)",
        [(p.survey_period, p.results_released, p.fielding_start, p.fielding_end) for p in periods.itertuples()],
    )

    # survey responses -> team-level counts only
    responses = read("survey/survey_responses.csv")
    responses = responses.rename(columns={"overall_satisfaction": "Q00"})
    counts: dict[tuple[str, str, str], list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
    n_resp: Counter[tuple[str, str]] = Counter()
    for row in responses[["team_id", "survey_period", *config.ITEM_IDS]].itertuples(index=False):
        team_id, survey_id, *answers = row
        n_resp[(team_id, survey_id)] += 1
        for item_id, answer in zip(config.ITEM_IDS, answers):
            if answer != "":
                counts[(team_id, survey_id, item_id)][int(Decimal(answer)) - 1] += 1
    del responses

    participation = read("survey/survey_participation.csv")
    for p in participation.itertuples():
        got = n_resp.get((p.team_id, p.survey_period), 0)
        if got != int(p.response_count):
            raise AssertionError(f"n mismatch {p.team_id} {p.survey_period}: {got} vs {p.response_count}")
    con.executemany(
        "INSERT INTO team_survey VALUES (?,?,?,?)",
        [(p.team_id, p.survey_period, int(p.eligible_count), int(p.response_count)) for p in participation.itertuples()],
    )
    con.executemany(
        "INSERT INTO item_counts VALUES (?,?,?,?,?,?,?,?)",
        [(t, s, i, *c) for (t, s, i), c in sorted(counts.items())],
    )

    # Synthetic Benchmark (DEMO PROFILE): per survey and item, cross-team distribution of reportable teams
    reportable = {(p.team_id, p.survey_period) for p in participation.itertuples() if int(p.response_count) >= config.MIN_N}
    pct_rows = []
    for survey_id in periods.survey_period:
        team_means: dict[str, dict[str, Fraction | None]] = defaultdict(dict)
        for (t, s, i), c in counts.items():
            if s == survey_id and (t, s) in reportable:
                team_means[t][i] = item_mean(*c)
        for item_id in (*config.ITEM_IDS, "OVERALL"):
            if item_id == "OVERALL":
                means = [overall_mean(m) for m in team_means.values()]
            else:
                means = [m.get(item_id) for m in team_means.values()]
            decs = [to_decimal(m) for m in means if m is not None]
            for mean, pct in sorted(empirical_percentiles(decs).items()):
                pct_rows.append((item_id, survey_id, str(mean), pct))
    con.executemany("INSERT INTO percentile_table VALUES (?,?,?,?)", pct_rows)

    # KPIs (DEMO PROFILE: annual windows)
    outcomes = read("business/business_outcomes.csv")
    windows = outcomes.groupby("survey_period")[["measured_from", "measured_to"]].first()
    con.executemany("INSERT INTO kpi_periods VALUES (?,?,?)",
                    [(sid, w.measured_from, w.measured_to) for sid, w in windows.iterrows()])
    kpi_rows = []
    for o in outcomes.itertuples():
        for metric_id in config.KPIS:
            value = getattr(o, metric_id)
            if value != "":
                kpi_rows.append((o.team_id, o.survey_period, metric_id, str(Decimal(value))))
    con.executemany("INSERT INTO kpi_values VALUES (?,?,?,?)", kpi_rows)

    # past actions, follow-ups and decisions (cleaned)
    actions = read("decisions/management_actions.csv")
    con.executemany(
        "INSERT INTO hist_actions VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (a.action_id, a.team_id, a.issue_focus, a.action_type, a.action_title, clean_owner(a.owner),
             clean_date(a.due_date, "management_actions.due_date"), a.status, a.expected_outcome,
             clean_date(a.created_at, "management_actions.created_at", with_time=True))
            for a in actions.itertuples()
        ],
    )
    followups = read("decisions/action_followups.csv")
    con.executemany(
        "INSERT INTO hist_followups VALUES (?,?,?,?,?)",
        [(f.followup_id, f.action_id, clean_date(f.followup_date, "action_followups.followup_date"),
          f.outcome_status, f.qualitative_feedback) for f in followups.itertuples()],
    )
    decisions = read("decisions/decision_history.csv")
    con.executemany(
        "INSERT INTO hist_decisions VALUES (?,?,?,?,?,?,?,?,?)",
        [(d.decision_id, d.team_id, d.action_id or None, clean_date(d.decision_date, "decision_history.decision_date"),
          d.issue_focus, d.summary, d.intervention, d.outcome_assessment, d.notes) for d in decisions.itertuples()],
    )

    for column, expected in EXPECTED_FIXES.items():
        if fixes[column] != expected:
            raise AssertionError(f"{column}: fixed {fixes[column]} values, README says {expected}")

    con.commit()
    summary = {
        table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("teams", "surveys", "team_survey", "item_counts", "percentile_table",
                      "kpi_values", "hist_actions", "hist_followups", "hist_decisions")
    }
    summary["below_min_n"] = con.execute(
        "SELECT COUNT(*) FROM team_survey WHERE n_respondents < ?", (config.MIN_N,)
    ).fetchone()[0]
    con.close()
    return summary


if __name__ == "__main__":
    result = build()
    print("Built", config.APP_DB.relative_to(config.ROOT), "(synthetic demo data)")
    for key, value in result.items():
        print(f"  {key:18} {value}")
    print("  cleaned values    ", dict(fixes))
