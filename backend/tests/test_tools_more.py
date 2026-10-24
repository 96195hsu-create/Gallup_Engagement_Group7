"""SPEC 13 tests 12 (annual version), 13 (executor part), 16; Q12 evidence."""

from datetime import date
from decimal import Decimal

import pytest

from tools.agenda import scale_minutes
from tools.evidence import kpi_evidence, q12_evidence
from tools.executor import ChatSession, ToolError, execute, tool_definitions

PERIODS = [("2026-Annual", date(2026, 9, 25)), ("2027-Annual", date(2027, 9, 24))]


def test_12_kpi_evidence_annual():
    vals = {"2026-Annual": Decimal("0.19")}
    ev = kpi_evidence("turnover_rate", "2026-Annual", date(2026, 10, 15), date(2026, 11, 14), PERIODS, vals)
    assert ev.status == "next_quarterly_update" and ev.after_period_id is None and ev.direction is None
    vals["2027-Annual"] = Decimal("0.15")
    ev = kpi_evidence("turnover_rate", "2026-Annual", date(2026, 10, 15), date(2027, 10, 5), PERIODS, vals)
    assert (ev.status, ev.after_period_id, ev.direction) == ("available", "2027-Annual", "better")
    ev = kpi_evidence("quality_score", "2026-Annual", date(2026, 10, 15), date(2027, 10, 5), PERIODS,
                      {"2026-Annual": Decimal("88"), "2027-Annual": Decimal("85")})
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


def test_13_tool_schemas_never_expose_session_ids():
    defs = tool_definitions()
    assert {d["name"] for d in defs} == {"get_item", "list_items", "compare", "get_levels_overall", "get_kpis",
                                         "get_commitments_history", "calculate", "sql_sandbox", "search_gallup_docs",
                                         "request_handoff"}
    for d in defs:
        assert not {"team_id", "cycle_id"} & set(d["parameters"]["properties"])
        assert "team_id" not in d["description"] and "T006" not in d["description"]


def test_13_executor_injects_the_team_and_ignores_model_team_id(agent_db):
    s = ChatSession(team_id="T006")
    row = execute("get_item", {"item_id": "Q02", "year": 2026, "team_id": "T099", "cycle_id": 999}, s)
    assert row["mean"] == 3.5833333333333335 and s.team_id == "T006"  # T099's Q02 is 1.11
    assert "team_id" not in row
    with pytest.raises(ToolError):
        execute("get_item", {"item_id": "Q13"}, s)
    with pytest.raises(ToolError):
        execute("drop_table", {}, s)
    with pytest.raises(ToolError):
        execute("get_item", {"item_id": "Q02", "owner": "x"}, s)
