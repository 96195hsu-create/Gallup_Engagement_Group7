"""SPEC 13 tests 12 (annual version), 13 (executor part), 16; Q12 evidence."""

from datetime import date
from decimal import Decimal

import pytest

from core.db import connect
from core.dispatch import session
from core.state_machine import active_cycle, run_action
from tools.agenda import scale_minutes
from tools.evidence import kpi_evidence, q12_evidence
from tools.executor import TOOL_SCHEMAS, ToolError, execute, tool_definitions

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
    for d in tool_definitions(list(TOOL_SCHEMAS)):
        assert not {"team_id", "cycle_id"} & set(d["parameters"]["properties"])


def test_13_executor_ignores_model_team_id(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        s = session(con, "T006", active_cycle(con, "T006")["cycle_id"])
        view = execute("get_item_view", {"item_id": "Q02", "team_id": "T001", "cycle_id": 999}, s)
        assert view["mean"] == "{{Q02.mean}}" and s.team_id == "T006"   # placeholder, not a number
        assert view["percentile"] == "{{Q02.percentile}}" and view["band"] in ("High", "Middle", "Low")
        with pytest.raises(ToolError):
            execute("get_item_view", {"item_id": "Q13"}, s)
        with pytest.raises(ToolError):
            execute("drop_table", {}, s)


def test_model_tools_return_no_raw_statistics(app_db, no_llm):
    import re

    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        s = session(con, "T006", active_cycle(con, "T006")["cycle_id"])
        for name, args in [("get_item_view", {"item_id": "Q02"}), ("get_level_view", {"level": "basic"}),
                           ("get_goal_view", {})]:
            out = execute(name, args, s)
            text = " ".join(str(v) for k, v in out.items() if k not in ("r_mean", "r_pct", "combined", "items"))
            assert not re.search(r"\b\d+\.\d+\b", text), (name, text)
