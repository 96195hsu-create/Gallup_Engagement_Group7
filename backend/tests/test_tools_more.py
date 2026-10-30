"""SPEC 13 tests 12 (annual version), 16; Q12 evidence. Test 13 (tool arguments) is in test_chat_tools.py."""

from datetime import date
from decimal import Decimal

import pytest

from tools.agenda import scale_minutes
from tools.evidence import kpi_evidence, q12_evidence

YEARS = [(2026, date(2026, 9, 25)), (2027, date(2027, 9, 24))]


def test_12_kpi_evidence_annual():
    """SPEC 13 test 12 with the v1.8 KpiEvidence (years, status "next_value"); the period version is void (task 06)."""
    vals = {2026: Decimal("0.19")}
    ev = kpi_evidence("turnover_rate", "lower", 2026, date(2026, 10, 15), date(2026, 11, 14), YEARS, vals)
    assert ev.status == "next_value" and ev.after_year is None and ev.direction is None
    vals[2027] = Decimal("0.15")
    ev = kpi_evidence("turnover_rate", "lower", 2026, date(2026, 10, 15), date(2027, 10, 5), YEARS, vals)
    assert (ev.status, ev.after_year, ev.direction) == ("available", 2027, "better")
    ev = kpi_evidence("quality_score", "higher", 2026, date(2026, 10, 15), date(2027, 10, 5), YEARS,
                      {2026: Decimal("88"), 2027: Decimal("85")})
    assert ev.direction == "worse"


def test_q12_evidence_needs_newer_survey_above_min_n():
    surveys = [("2026-Annual", date(2026, 9, 30)), ("2027-Annual", date(2027, 9, 29))]
    ranked = ("2026-Annual", date(2026, 9, 30))
    assert q12_evidence(ranked, ["Q02"], date(2026, 11, 14), surveys, lambda s: True) == []
    ev = q12_evidence(ranked, ["Q02", "Q06"], date(2027, 10, 5), surveys, lambda s: True)
    assert [(e.item_id, e.after_survey_id) for e in ev] == [("Q02", "2027-Annual"), ("Q06", "2027-Annual")]
    assert q12_evidence(ranked, ["Q02"], date(2027, 10, 5), surveys, lambda s: False) == []


def test_16_agenda_minutes():
    assert scale_minutes([10, 10, 10, 10], 30) == [8, 8, 7, 7]
    assert scale_minutes([5, 5, 15, 5], 30) == [5, 5, 15, 5]
