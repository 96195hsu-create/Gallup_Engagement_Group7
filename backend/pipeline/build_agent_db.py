"""Build the read-only data/agent.db from data/app.db (SPEC v1.7 3.4, task 03 B1).

ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.

    uv run python pipeline/build_agent_db.py   (from backend/; build_app_db.py also runs it)

Runs after the app.db build and after every confirmed record or commitment status change (SPEC 3.2). The agents'
tools read only this file, one team at a time, through tools/sandbox.py.

What goes in: team-level item scores, ranking results, level scores, overall, KPIs, confirmed commitments and
history, for survey years with at least MIN_N respondents (team decision 2026-10-22, spec/OPEN_ITEMS.md #30) that are
released on clock.today(). A change against a hidden year is NULL. Numbers are the app's own (core/results.py),
unrounded. Names from the team member list are replaced by "Team member".
What never goes in: answer counts, the member list, owners (only assigned yes / no), drafts, forms, reminders,
preferences, chat turns, agent calls, Q12 item text, team_score / org_average.
The file is written under a temporary name, made read-only and swapped in, so a reader never sees half a database.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from core import clock  # noqa: E402
from core.db import connect  # noqa: E402
from core.results import team_results  # noqa: E402
from core.team_members import replace_names  # noqa: E402
from tools.ranking import rank_items  # noqa: E402
from tools.stats import change  # noqa: E402

# SPEC 3.4 sandbox tables plus team_id (the sandbox copies one team's rows without it). Column names are the contract.
SCHEMA = """
CREATE TABLE item_scores (team_id TEXT, year INTEGER, item_id TEXT, level TEXT, short_name TEXT, mean REAL,
                          change_vs_prev REAL, percentile INTEGER, respondents INTEGER, mean_rank REAL,
                          percentile_rank REAL, combined_rank REAL, picked_this_cycle TEXT);
CREATE TABLE level_scores (team_id TEXT, year INTEGER, level TEXT, mean REAL);
CREATE TABLE overall (team_id TEXT, year INTEGER, overall_mean REAL, overall_percentile INTEGER, respondents INTEGER,
                      response_rate REAL);
CREATE TABLE kpis (team_id TEXT, year INTEGER, metric TEXT, value REAL, direction TEXT);
CREATE TABLE commitments (team_id TEXT, cycle INTEGER, item_id TEXT, action_text TEXT, status TEXT, due_date TEXT,
                          assigned TEXT);
CREATE TABLE history (team_id TEXT, cycle INTEGER, item_id TEXT, decision_summary TEXT, date TEXT,
                      follow_up_label TEXT);
"""


def _num(value) -> float | None:
    return None if value is None else float(value)


def _scores(src: sqlite3.Connection, out: sqlite3.Connection, team_id: str, surveys: list[sqlite3.Row],
            short: dict[str, str]) -> None:
    for s in surveys:
        r = team_results(src, team_id, s["survey_id"])
        if r.hidden:
            continue
        ranking = rank_items(list(r.items.values()), s["survey_id"])
        ranks = {row.item_id: row for row in ranking.rows}
        picks = {p.item_id: role for role, ps in (("strength", [ranking.strength] if ranking.strength else []),
                                                  ("opportunity", ranking.opportunities)) for p in ps}
        level_of = {i: config.LEVELS[key][0] for key, (_, _, items) in config.LEVELS.items() for i in items}
        out.executemany("INSERT INTO item_scores VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", [
            (team_id, s["year"], i, level_of.get(i), short[i], _num(x.mean), _num(change(x.mean, x.prev_mean)),
             x.percentile, r.n_respondents, *(_num(getattr(ranks.get(i), f, None)) for f in ("r_mean", "r_pct", "combined")),
             picks.get(i))
            for i, x in r.items.items()])
        out.executemany("INSERT INTO level_scores VALUES (?,?,?,?)",
                        [(team_id, s["year"], lv.name, _num(lv.mean)) for lv in r.levels])
        out.execute("INSERT INTO overall VALUES (?,?,?,?,?,?)",
                    (team_id, s["year"], _num(r.overall.mean), r.overall.percentile, r.n_respondents,
                     r.n_respondents / r.eligible_count if r.eligible_count else None))
        out.executemany("INSERT INTO kpis VALUES (?,?,?,?,?)", [
            (team_id, s["year"], m, float(v), f"{config.KPIS[m][1]}_is_better") for m, v in src.execute(
                "SELECT metric_id, value FROM kpi_values WHERE team_id=? AND year=? ORDER BY metric_id",
                (team_id, s["year"])) if m in config.KPIS])


def _plans(src: sqlite3.Connection, out: sqlite3.Connection, team_id: str, names: list[str]) -> None:
    """Confirmed commitments and history: names replaced, owners only as assigned yes / no."""
    out.executemany("INSERT INTO commitments VALUES (?,?,?,?,?,?,?)", [
        (team_id, r["cycle_number"], r["item_id"], replace_names(r["text"], names), r["status"], r["due_date"],
         "no" if r["owner_member_id"] is None else "yes")
        for r in src.execute("SELECT c.*, cy.cycle_number FROM commitments c JOIN cycles cy USING (cycle_id) "
                             "JOIN records rec USING (record_id) WHERE cy.team_id=? AND cy.deleted_on IS NULL AND rec.replaced_by IS NULL "
                             "ORDER BY c.commitment_id", (team_id,))])
    rows = []
    for a in src.execute("SELECT * FROM earlier_actions WHERE team_id=? ORDER BY decided_on, action_id", (team_id,)):
        follow_ups = json.loads(a["follow_ups_json"])
        rows.append((team_id, None, a["item_id"], replace_names(a["what_was_done"], names), a["decided_on"],
                     follow_ups[-1]["outcome_label"] if follow_ups else None))
    for r in src.execute("SELECT rec.kind, rec.json, rec.confirmed_on, cy.cycle_number FROM records rec "
                         "JOIN cycles cy USING (cycle_id) WHERE cy.team_id=? AND cy.deleted_on IS NULL AND rec.replaced_by IS NULL "
                         "AND rec.kind IN ('review', 'decision') ORDER BY rec.record_id", (team_id,)):
        body = json.loads(r["json"])
        text = body.get("summary_text") if r["kind"] == "review" else f"Decision: {body['choice'].replace('_', ' ')}"
        if text:
            rows.append((team_id, r["cycle_number"], None, replace_names(text, names), r["confirmed_on"], None))
    out.executemany("INSERT INTO history VALUES (?,?,?,?,?,?)", rows)


def build(app_db: Path | None = None, agent_db: Path | None = None) -> dict[str, int]:
    app_db, agent_db = Path(app_db or config.APP_DB), Path(agent_db or config.AGENT_DB)
    with connect(app_db):  # an older app.db gets its new columns first; this run only reads it
        pass
    src = sqlite3.connect(app_db.resolve().as_uri() + "?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    fd, tmp_name = tempfile.mkstemp(prefix=agent_db.name + ".", suffix=".tmp", dir=agent_db.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    out = sqlite3.connect(tmp)
    try:
        out.executescript(SCHEMA)
        surveys = src.execute("SELECT * FROM surveys WHERE date <= ? ORDER BY date",
                              (clock.today().isoformat(),)).fetchall()
        short = dict(src.execute("SELECT item_id, short_name FROM items").fetchall())
        names = [r[0] for r in src.execute("SELECT DISTINCT display_name FROM team_members")]
        for (team_id,) in src.execute("SELECT team_id FROM teams ORDER BY team_id").fetchall():
            _scores(src, out, team_id, surveys, short)
            _plans(src, out, team_id, names)
        out.commit()
        counts = {t: out.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("item_scores", "level_scores", "overall", "kpis", "commitments", "history")}
    except BaseException:
        out.close()
        tmp.unlink(missing_ok=True)
        raise
    finally:
        src.close()
    out.close()
    # Windows cannot replace the previous read-only file. Make it writable only for
    # the atomic swap, then restore read-only permissions on the completed agent DB.
    if agent_db.exists():
        os.chmod(agent_db, 0o666)
    os.replace(tmp, agent_db)
    os.chmod(agent_db, 0o444)  # agent tools only read it
    return counts


if __name__ == "__main__":
    for key, value in build().items():
        print(f"  {key:18} {value}")
