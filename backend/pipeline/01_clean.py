"""Step 1 of the cleaned layer (spec/cleaned_layer_v1.0.md): read raw, fix values, convert types.

SYNTHETIC DATA - for demo purposes only.
- Reads every raw CSV as text (dtype=str, keep_default_na=False). Raw is read-only.
- Fixes only the two known issues: 5 date columns -> ISO; department / owner letter case -> canonical.
  Anything it does not recognise stops the run (no guessing, no errors='coerce').
- Drops employees.department (decision 9). No rows deleted, no blanks filled.
- Writes data/cleaned/csv/<table>.csv and data/cleaned/cleaning_log.csv (expected 731 changes: 222 dates, 509 names).
"""

from __future__ import annotations

import csv
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

RAW = config.DATASET_DIR / "data"
OUT = config.CLEANED_DIR

# (raw path, table) in load order
TABLES = [
    ("org_hr/organizations.csv", "organizations"), ("org_hr/departments.csv", "departments"),
    ("org_hr/teams.csv", "teams"), ("org_hr/employees.csv", "employees"),
    ("org_hr/manager_assignments.csv", "manager_assignments"), ("survey/survey_periods.csv", "survey_periods"),
    ("survey/q12_items.csv", "q12_items"), ("survey/survey_participation.csv", "survey_participation"),
    ("survey/survey_responses.csv", "survey_responses"), ("business/business_outcomes.csv", "business_outcomes"),
    ("decisions/action_library.csv", "action_library"), ("decisions/management_actions.csv", "management_actions"),
    ("decisions/action_followups.csv", "action_followups"), ("decisions/decision_history.csv", "decision_history"),
]
DATE_COLUMNS = {
    "employees": ["termination_date"], "management_actions": ["due_date", "created_at"],
    "action_followups": ["followup_date"], "decision_history": ["decision_date"],
}
OWNER_ROLES = ["Team manager", "Team lead", "Department head", "HR business partner", "L&D partner"]
INTEGER_COLUMNS = {
    "employees": ["hire_year"], "survey_participation": ["eligible_count", "response_count"],
    "survey_responses": [f"Q{i:02d}" for i in range(1, 13)],
}
REAL_COLUMNS = {
    "survey_responses": ["overall_satisfaction"],
    "business_outcomes": ["customer_experience_score", "turnover_rate", "absenteeism_rate", "quality_score",
                          "productivity_rate", "safety_incident_rate", "gross_margin_rate", "shrinkage_rate"],  # v3.5
}


class CleaningError(ValueError):
    pass


def iso_date(value: str, where: str) -> str:
    """YYYY-MM-DD, YYYY/MM/DD or MM/DD/YYYY (month first); keeps a time part. Anything else stops."""
    date_part, _, time_part = value.partition(" ")
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            iso = datetime.strptime(date_part, fmt).date().isoformat()
            return f"{iso} {time_part}" if time_part else iso
        except ValueError:
            continue
    raise CleaningError(f"{where}: unknown date format {value!r}")


def canonical(value: str, options: list[str], where: str) -> str:
    for option in options:
        if value.lower() == option.lower():
            return option
    raise CleaningError(f"{where}: {value!r} matches no canonical name")


def clean(raw_dir: Path = RAW) -> tuple[dict[str, pd.DataFrame], list[dict]]:
    frames = {t: pd.read_csv(raw_dir / p, dtype=str, keep_default_na=False) for p, t in TABLES}
    log: list[dict] = []
    departments = list(frames["departments"].department_name)

    def fix(table: str, column: str, fn) -> None:
        df = frames[table]
        for i, value in df[column].items():
            if value == "":
                continue
            new = fn(value, f"{table}.{column} row {i}")
            if new != value:
                kind = "date" if column in DATE_COLUMNS.get(table, []) else "name"
                log.append({"table": table, "column": column, "row": i, "kind": kind, "old": value, "new": new})
                df.at[i, column] = new

    for table, columns in DATE_COLUMNS.items():
        for column in columns:
            fix(table, column, iso_date)
    for table in ("employees", "survey_responses"):
        fix(table, "department", lambda v, w: canonical(v, departments, w))
    fix("management_actions", "owner", lambda v, w: canonical(v, OWNER_ROLES, w))

    frames["employees"] = frames["employees"].drop(columns=["department"])  # decision 9
    return frames, log


def typed(table: str, df: pd.DataFrame) -> list[tuple]:
    """Integers, reals and NULLs for loading into the strict schema; ids stay text."""
    ints, reals = set(INTEGER_COLUMNS.get(table, [])), set(REAL_COLUMNS.get(table, []))

    def convert(column: str, value: str):
        if value == "":
            return None
        if column in ints:
            return int(value)
        if column in reals:
            return float(value)
        return value

    return [tuple(convert(c, v) for c, v in zip(df.columns, row)) for row in df.itertuples(index=False)]


def write(frames: dict[str, pd.DataFrame], log: list[dict], out: Path = OUT) -> None:
    (out / "csv").mkdir(parents=True, exist_ok=True)
    for table, df in frames.items():
        df.to_csv(out / "csv" / f"{table}.csv", index=False)
    with open(out / "cleaning_log.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["table", "column", "row", "kind", "old", "new"])
        writer.writeheader()
        writer.writerows(log)


def raw_metadata(raw_dir: Path = RAW) -> list[tuple]:
    con = sqlite3.connect(raw_dir / "engagement_raw.sqlite")
    rows = con.execute("SELECT organization_id, key, value FROM _dataset_metadata").fetchall()
    con.close()
    return rows


if __name__ == "__main__":
    frames, log = clean()
    write(frames, log)
    print(f"cleaned {len(frames)} tables, {len(log)} changes -> {OUT.relative_to(config.REPO)}/")
