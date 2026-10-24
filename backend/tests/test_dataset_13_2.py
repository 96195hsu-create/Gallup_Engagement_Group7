"""SPEC v1.7 13.2 dataset tests (Support Center - Evening, 2026 vs 2025), read from app.db.

MIN_N counts respondents (team decision 2026-10-22, spec/OPEN_ITEMS.md #30); with it the handbook's numbers hold.
SPEC 13.2: if app.db ever gives a different value, do not change code to match; mark the test xfail(strict=True) with
the OPEN_ITEMS number and tell the team.
"""

from core.db import connect
from core.results import team_results
from tools.ranking import rank_items
from tools.stats import fmt_change, fmt_mean, fmt_percentile


def _t006():
    with connect() as con:
        return team_results(con, "T006", "2026-Annual")


def test_9_team_size_shows_results(app_db):
    r = _t006()
    assert (r.n_respondents, r.eligible_count, r.hidden) == (55, 68, False)


def test_10_ranking(app_db):
    r = _t006()
    k = rank_items(list(r.items.values()), "2026-Annual")
    assert k.strength.item_id == "Q12" and r.items["Q12"].percentile == 83
    assert [p.item_id for p in k.opportunities] == ["Q07", "Q02"]
    assert (r.items["Q07"].percentile, r.items["Q02"].percentile) == (23, 37)


def test_11_overall(app_db):
    r = _t006()
    assert fmt_mean(r.overall.mean) == "3.93" and fmt_change(r.overall.mean - r.overall.prev_mean) == "+0.11"
    assert fmt_percentile(r.overall.percentile) == "71st (Middle)"
    assert set(r.declines) >= {"Q07", "Q02"}
