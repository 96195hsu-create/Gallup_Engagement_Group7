"""SPEC 13 acceptance tests 1-6 and 11 on the case-scorecard fixture."""

from decimal import Decimal
from datetime import date

import pandas as pd
import pytest

from tools.levels import level_scores
from tools.plan_check import CommitmentIn, check_plan
from tools.ranking import rank_items
from tools.stats import ItemStat, change, fmt_change, fmt_mean, fmt_percentile, is_decline, overall_mean


@pytest.fixture
def stats() -> dict[str, ItemStat]:
    df = pd.read_csv("tests/fixtures/case_scorecard.csv", dtype=str)
    return {
        r.item_id: ItemStat(r.item_id, Decimal(r.mean), Decimal(r.prev_mean), int(r.percentile), 20)
        for r in df.itertuples()
    }


def test_1_ranking(stats):
    r = rank_items(list(stats.values()), "S2")
    assert r.strength.item_id == "Q03"
    assert r.strength.decided_by == "foundational" and r.strength.tied_with == ["Q10"]
    combined = {row.item_id: row.combined for row in r.rows}
    assert combined["Q03"] == Decimal("2.5")
    o1, o2 = r.opportunities
    assert (o1.item_id, o1.decided_by, combined["Q02"]) == ("Q02", "no_tie", Decimal("12"))
    assert (o2.item_id, o2.decided_by, sorted(o2.tied_with)) == ("Q06", "foundational", ["Q09", "Q11"])
    assert combined["Q06"] == Decimal("8.5")


@pytest.mark.parametrize("method", ["min", "dense"])
def test_1_sensitivity(stats, method):
    r = rank_items(list(stats.values()), "S2", method=method)
    assert [r.strength.item_id] + [p.item_id for p in r.opportunities] == ["Q03", "Q02", "Q06"]


def test_2_decline(stats):
    flagged = [i for i, s in stats.items() if is_decline(change(s.mean, s.prev_mean))]
    assert flagged == ["Q02"]
    assert fmt_change(change(stats["Q02"].mean, stats["Q02"].prev_mean)) == "−0.17"
    assert fmt_change(change(stats["Q01"].mean, stats["Q01"].prev_mean)) == "−0.02"


def test_3_levels(stats):
    got = {
        l.level: (fmt_mean(l.mean), fmt_mean(l.prev_mean), fmt_change(l.change), l.lowest_percentile_item)
        for l in level_scores(stats)
    }
    assert got == {
        "basic": ("4.42", "4.52", "−0.10", "Q02"),
        "individual": ("4.47", "4.37", "+0.11", "Q06"),
        "teamwork": ("4.47", "4.38", "+0.09", "Q09"),
        "growth": ("4.49", "4.35", "+0.15", "Q11"),
    }


def test_4_overall(stats):
    mean = overall_mean({i: s.mean for i, s in stats.items()})
    prev = overall_mean({i: s.prev_mean for i, s in stats.items()})
    assert mean == Decimal("4.465")
    assert (fmt_mean(mean), fmt_mean(prev), fmt_change(change(mean, prev))) == ("4.47", "4.39", "+0.08")


@pytest.mark.parametrize("pct,text", [(75, "75th (High)"), (74, "74th (Middle)"), (50, "50th (Middle)"),
                                      (49, "49th (Low)"), (81, "81st (High)"), (72, "72nd (Middle)"),
                                      (13, "13th (Low)")])
def test_5_percentile_format(pct, text):
    assert fmt_percentile(pct) == text


def test_6_excluded(stats):
    stats["Q12"] = ItemStat("Q12", stats["Q12"].mean, stats["Q12"].prev_mean, None, 20)
    r = rank_items(list(stats.values()), "S2")
    assert "Q12" in r.excluded
    assert r.strength.item_id == "Q03" and r.strength.decided_by == "foundational"
    assert [p.item_id for p in r.opportunities] == ["Q02", "Q06"]


def test_11_plan_check():
    """SPEC 13 test 11. Owners are team_members ids; code sets owner_is_manager from the member list (the name
    matching of earlier versions is void, task 06 Part 5)."""
    rows = [CommitmentIn(key=str(i), owner_member_id=o, owner_is_manager=m, due_date=date(2026, 11, 30))
            for i, (o, m) in enumerate([(1, True), (1, True), (2, False)])]
    pc = check_plan(rows, date(2026, 11, 14))
    assert [f.code for f in pc.flags] == ["manager_heavy"]
    assert pc.manager_count == 2 and pc.count == 3


def test_2_ranking_ignores_goal_and_decline(app_db, no_llm):
    """SPEC 13 test 2 (second half): ranking is identical with or without flags, and for every goal."""
    import config
    from core.db import connect
    from core.results import team_results
    from core.state_machine import run_action

    rankings = set()
    for i, metric in enumerate(config.KPIS):
        with connect() as con:
            con.execute("UPDATE cycles SET status='closed' WHERE team_id='T006'")
            run_action(con, "T006", "set_goal", {"metric_id": metric})
            rankings.add(con.execute("SELECT json FROM rankings ORDER BY ranking_id DESC LIMIT 1").fetchone()["json"])
            plain = rank_items(list(team_results(con, "T006", "2026-Annual").items.values()), "2026-Annual")
    assert len(rankings) == 1 and rankings.pop() == plain.model_dump_json()
