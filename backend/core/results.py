"""Team results for one survey: item stats, overall, levels, decline flags (SPEC 4).

Every number here is computed by code. MIN_N is enforced before anything is computed.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal

from pydantic import BaseModel

import config
from tools.levels import LevelScore, level_scores
from tools.stats import ItemStat, change, is_decline, item_mean, overall_mean, to_decimal


class TeamResults(BaseModel):
    team_id: str
    survey_id: str
    prev_survey_id: str | None
    n_respondents: int
    eligible_count: int
    hidden: bool  # True when fewer than MIN_N people responded: no numbers may be shown
    items: dict[str, ItemStat] = {}
    overall: ItemStat | None = None
    levels: list[LevelScore] = []
    declines: list[str] = []

    model_config = {"arbitrary_types_allowed": True}


def surveys(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute("SELECT * FROM surveys ORDER BY date").fetchall()


def current_survey_id(con: sqlite3.Connection, on: str) -> str | None:
    row = con.execute("SELECT survey_id FROM surveys WHERE date <= ? ORDER BY date DESC LIMIT 1", (on,)).fetchone()
    return row["survey_id"] if row else None


def previous_survey_id(con: sqlite3.Connection, survey_id: str) -> str | None:
    row = con.execute(
        "SELECT survey_id FROM surveys WHERE date < (SELECT date FROM surveys WHERE survey_id = ?) "
        "ORDER BY date DESC LIMIT 1", (survey_id,)).fetchone()
    return row["survey_id"] if row else None


def respondents(con: sqlite3.Connection, team_id: str, survey_id: str) -> tuple[int, int]:
    row = con.execute("SELECT n_respondents, n_eligible FROM team_survey WHERE team_id=? AND survey_id=?",
                      (team_id, survey_id)).fetchone()
    return (row["n_respondents"], row["n_eligible"]) if row else (0, 0)


def check_min_n(con: sqlite3.Connection, team_id: str, survey_id: str) -> bool:
    """MIN_N is compared with the RESPONDENTS of that survey (team decision 2026-10-22, spec/OPEN_ITEMS.md #30), as in
    data package v3.5. SPEC v1.7 2.4 says team size; the team chose respondents so results of 3 people stay hidden."""
    return respondents(con, team_id, survey_id)[0] >= config.MIN_N


def _item_means(con, team_id, survey_id) -> tuple[dict[str, Decimal | None], dict[str, int]]:
    means, ns = {}, {}
    for r in con.execute("SELECT * FROM item_counts WHERE team_id=? AND survey_id=?", (team_id, survey_id)):
        c = (r["c1"], r["c2"], r["c3"], r["c4"], r["c5"])
        means[r["item_id"]] = to_decimal(item_mean(*c))
        ns[r["item_id"]] = sum(c)
    return means, ns


def _benchmarks(con, team_id, survey_id) -> dict[str, int]:
    """Synthetic Benchmark percentiles written by the build (SPEC 4.5), per item and OVERALL."""
    return dict(con.execute("SELECT item_id, percentile FROM benchmarks WHERE team_id=? AND survey_id=?",
                            (team_id, survey_id)).fetchall())


def team_results(con: sqlite3.Connection, team_id: str, survey_id: str) -> TeamResults:
    n, eligible = respondents(con, team_id, survey_id)
    prev_id = previous_survey_id(con, survey_id)
    base = dict(team_id=team_id, survey_id=survey_id, prev_survey_id=prev_id, n_respondents=n, eligible_count=eligible)
    if not check_min_n(con, team_id, survey_id):
        return TeamResults(**base, hidden=True)

    means, ns = _item_means(con, team_id, survey_id)
    prev_means: dict[str, Decimal | None] = {}
    if prev_id and check_min_n(con, team_id, prev_id):  # a sub-MIN_N previous survey gives no change
        prev_means, _ = _item_means(con, team_id, prev_id)

    pct = _benchmarks(con, team_id, survey_id)
    items = {i: ItemStat(i, means.get(i), prev_means.get(i), pct.get(i), ns.get(i, 0)) for i in config.ITEM_IDS}
    ov_mean = overall_mean(means)
    ov_prev = overall_mean(prev_means) if prev_means else None
    overall = ItemStat("OVERALL", ov_mean, ov_prev, pct.get("OVERALL"), n)
    declines = [i for i in config.Q12_IDS if is_decline(change(items[i].mean, items[i].prev_mean))]
    return TeamResults(**base, hidden=False, items=items, overall=overall,
                       levels=level_scores(items), declines=declines)
