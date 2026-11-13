"""Evaluation v5.1, section 3.3: ranking rule sensitivity (scripts/ranking_sensitivity.py). Code only, no model."""

from decimal import Decimal

import pandas as pd
import pytest

import config
from scripts import ranking_sensitivity as rs
from tools.stats import ItemStat, empirical_percentiles


def _case() -> list[ItemStat]:
    df = pd.read_csv("tests/fixtures/case_scorecard.csv", dtype=str)
    return [ItemStat(r.item_id, Decimal(r.mean), Decimal(r.prev_mean), int(r.percentile), 10) for r in df.itertuples()]


def test_p0_is_the_app_formula():
    means = [Decimal(x) for x in ("3.10", "3.20", "3.20", "3.40", "3.50", "3.60", "3.70", "3.80", "3.90", "4.00")]
    assert {m: rs.percentile(m, means, "P0") for m in means} == empirical_percentiles(means)


def test_percentile_methods_on_ties():
    means = [Decimal(x) for x in ("3.00", "3.00", "3.50", "4.00", "4.10", "4.20", "4.30", "4.40", "4.50", "4.60")]
    assert rs.percentile(Decimal("3.00"), means, "P0") == 20   # 2 of 10 at or below
    assert rs.percentile(Decimal("3.00"), means, "P1") == 1    # 0 below, clamped to 1
    assert rs.percentile(Decimal("3.00"), means, "P2") == 10   # (0 + 0.5 x 2) / 10
    assert rs.percentile(Decimal("4.60"), means, "P0") == 99   # 100, clamped to 99


def test_fewer_than_10_peers_gives_no_percentile():
    means = [Decimal("3.0")] * 9
    assert rs.percentile(Decimal("3.0"), means, "P0") is None


def test_course_case_same_picks_under_every_rank_method():
    for method in ("average", "min", "dense"):
        assert rs.picks(_case(), method) == ("Q03", ("Q02", "Q06")), method


def test_compare_labels_changes():
    base = ("Q12", ("Q07", "Q02"))
    assert rs.compare(base, ("Q12", ("Q07", "Q02"))) == "unchanged"
    assert rs.compare(base, ("Q12", ("Q02", "Q07"))) == "order_swap_only"
    assert rs.compare(base, ("Q12", ("Q07", "Q11"))) == "opportunity_set_changed"
    assert rs.compare(base, ("Q10", ("Q07", "Q02"))) == "strength_changed"


@pytest.mark.skipif(not (config.APP_DB.exists() and config.AGENT_DB.exists()), reason="needs data/app.db and data/agent.db")
def test_baseline_reproduces_stored_picks(tmp_path):
    result = rs.run(out_dir=tmp_path)
    assert result["baseline_mismatches"] == []
    assert result["percentile_mismatches"] == []
    assert result["team_years"] > 0
