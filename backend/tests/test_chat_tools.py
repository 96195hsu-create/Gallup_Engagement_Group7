"""Task 04 section 4 / SPEC v1.7 8.2: the chat tools, run by code on the session team's sandbox."""

import pytest

from core.team_members import replace_names
from tools.executor import ChatSession, ToolError, execute


def run(name, args, s=None):
    s = s or ChatSession(team_id="T006")
    out = execute(name, args, s)
    s.calls.append({"name": name, "args": args, "result": out})
    return out


def test_get_item_defaults_to_the_latest_year(agent_db):
    row = run("get_item", {"item_id": "Q07"})
    assert (row["year"], row["percentile"], row["picked_this_cycle"]) == (2026, 23, "opportunity")
    assert run("get_item", {"item_id": "Q07", "year": 2025})["change_vs_prev"] is None
    assert run("get_item", {"item_id": "Q05"})["found"] is False


def test_list_items_sorts_and_filters(agent_db):
    drops = run("list_items", {"sort_by": "change", "order": "asc", "limit": 2})["items"]
    assert [r["item_id"] for r in drops] == ["Q02", "Q07"]  # largest drop first; Q00 never listed
    lowest = run("list_items", {"sort_by": "percentile"})["items"]
    assert lowest[0]["item_id"] == "Q07" and all(r["item_id"] != "Q00" for r in lowest)
    basic = run("list_items", {"sort_by": "mean", "level": "basic", "order": "desc"})["items"]
    assert [r["item_id"] for r in basic] == ["Q01", "Q02"]


def test_compare_two_items_two_years_or_the_level_mean(agent_db):
    assert run("compare", {"item_id": "Q02", "other_item_id": "Q07"})["b"]["item_id"] == "Q07"
    assert run("compare", {"item_id": "Q02", "other_year": 2025})["b"]["year"] == 2025
    assert run("compare", {"item_id": "Q02", "vs_level_mean": True})["b"]["mean"] == 3.875
    with pytest.raises(ToolError):
        run("compare", {"item_id": "Q02"})


def test_levels_overall_kpis_commitments(agent_db):
    lo = run("get_levels_overall", {})
    assert lo["overall"]["overall_percentile"] == 71 and len(lo["levels"]) == 2
    kpis = run("get_kpis", {"metric": "turnover_rate"})["kpis"]
    assert [k["year"] for k in kpis] == [2025, 2026] and kpis[0]["unit"] == "percent" and kpis[0]["better"] == "lower"
    ch = run("get_commitments_history", {"item_id": "Q07"})
    assert ch["commitments"][0]["assigned"] == "yes" and ch["history"][0]["date"] == "2022-04"
    assert run("get_commitments_history", {"status": "done"})["commitments"] == []


def test_calculate_uses_numbers_from_tool_results_only(agent_db):
    s = ChatSession(team_id="T006")
    run("compare", {"item_id": "Q02", "other_year": 2025}, s)
    assert run("calculate", {"operation": "difference", "values": [3.5833333333333335, 3.8181818181818183]}, s) \
        == {"operation": "difference", "result": "-0.2348"}
    assert run("calculate", {"operation": "difference", "values": [3.58, 3.82]}, s)["result"] == "-0.2400"  # rounded copies
    assert run("calculate", {"operation": "average", "values": [3.58, 3.82]}, s)["result"] == "3.7000"
    with pytest.raises(ToolError, match="earlier tool result"):
        run("calculate", {"operation": "difference", "values": [4.5, 3.58]}, s)
    with pytest.raises(ToolError):
        run("calculate", {"operation": "ratio", "values": [3.58]}, s)


def test_sql_may_be_fixed_once(agent_db):
    s = ChatSession(team_id="T006")
    with pytest.raises(ToolError, match="no such column"):
        run("sql_sandbox", {"sql": "SELECT owner FROM commitments"}, s)
    with pytest.raises(ToolError, match="Score record"):
        run("sql_sandbox", {"sql": "SELECT nope FROM commitments"}, s)
    with pytest.raises(ToolError, match="no more SQL"):
        run("sql_sandbox", {"sql": "SELECT status FROM commitments"}, s)
    assert run("sql_sandbox", {"sql": "SELECT status FROM commitments ORDER BY 1"})["rows"] == [["in_progress"], ["not_started"]]


def test_handoffs_are_not_available_in_demo_0():
    assert run("request_handoff", {"target": "coach.adjust_kit", "instruction": "make it 20 minutes"}) \
        == {"available": False, "page": "2"}
    assert run("request_handoff", {"target": "plan.assistant_prep_review"})["page"] == "4"
    with pytest.raises(ToolError):
        run("request_handoff", {"target": "coach.write_record"})


def test_gallup_search_with_no_sources_is_empty():
    assert run("search_gallup_docs", {"query": "recognition"}) == {"passages": []}


def test_names_from_the_member_list_are_replaced():
    names = ["Ann Lee", "Ann", "Demo Manager"]
    assert replace_names("ann lee and ANN met Demo Manager; Annie stayed.", names) \
        == "Team member and Team member met Team member; Annie stayed."


def test_tool_results_never_carry_listed_names(agent_db):
    s = ChatSession(team_id="T006", names=["Order"])
    out = run("get_commitments_history", {}, s)
    assert all("Order" not in c["action_text"] for c in out["commitments"])
