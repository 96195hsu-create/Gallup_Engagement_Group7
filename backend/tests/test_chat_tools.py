"""Chat tools (SPEC 8.2, 8.3; task 04 section 4) on a temporary agent.db. No model."""

from decimal import Decimal

import pytest

from chat_fixtures import make_agent_db, passages
from tools.chat_tools import AgentData, ChatTools, safe_eval


def tools(tmp_path, schema="pipeline", **kw):
    data = AgentData(make_agent_db(tmp_path / "agent.db", schema), "T006")
    return ChatTools(data=data, search=passages, **kw)


@pytest.mark.parametrize("schema", ["pipeline", "legacy"])
def test_both_agent_db_schemas_map_and_get_item_works(tmp_path, schema):
    t = tools(tmp_path, schema)
    assert t.data.missing() == []
    r = t.run("get_item", {"item_id": "Q07"})
    assert r["available"] and r["year"] == 2026 and r["mean"] == "2.7731" and r["card_role"] == "opportunity"
    assert r["combined_rank"] == "12"


def test_team_id_from_the_model_is_dropped_and_other_teams_never_appear(tmp_path):
    t = tools(tmp_path)
    r = t.run("get_item", {"item_id": "Q07", "team_id": "T999"})
    assert r["mean"] == "2.7731"  # T006, not T999's 4.9
    assert all(row["item_id"] != "Q07" or row["mean"] != "4.9" for row in t.run("list_items", {})["items"])


def test_list_items_sorts_and_excludes_q00(tmp_path):
    r = tools(tmp_path).run("list_items", {"sort_by": "change", "order": "asc", "limit": 2})
    assert [i["item_id"] for i in r["items"]] == ["Q07", "Q02"]
    r = tools(tmp_path).run("list_items", {"level": "teamwork", "sort_by": "percentile", "order": "desc"})
    assert [i["item_id"] for i in r["items"]] == ["Q10", "Q08", "Q09", "Q07"]


def test_missing_year_is_reported_not_filled(tmp_path):
    r = tools(tmp_path).run("get_item", {"item_id": "Q07", "year": 2024})
    assert r["available"] is False and "hidden" in r["reason"]


def test_compare_against_level_returns_both_values_only(tmp_path):
    r = tools(tmp_path).run("compare", {"item_id": "Q07", "against_level": True})
    assert r["a"]["mean"] == "2.7731" and r["b"]["mean"] == "3.6431" and "difference" not in r


def test_calculate_uses_only_tool_values(tmp_path):
    t = tools(tmp_path)
    t.run("compare", {"item_id": "Q07", "against_level": True})
    assert t.run("calculate", {"expression": "3.6431 - 2.7731"})["result"] == "0.87"
    assert "error" in t.run("calculate", {"expression": "3.6431 - 1.5"})  # 1.5 is not a tool value
    assert "error" in t.run("calculate", {"expression": "__import__('os')"})
    assert t.values[-1].value == Decimal("0.87")


def test_safe_eval_allows_small_integer_divisors():
    assert safe_eval("(4 + 2) / 3", lambda d: True) == 2


def test_commitments_show_assignment_not_names_and_history(tmp_path):
    r = tools(tmp_path).run("get_commitments_history", {})
    assert {c["action_text"]: c["is_assigned"] for c in r["commitments"]} == {
        "Hold a weekly check-in": True, "Simplify the request form": False}
    assert r["history"][0]["decision_month"] == "2025-03"


def test_passages_are_limited_per_message(tmp_path):
    t = tools(tmp_path, rag_k=3)
    first = t.run("search_gallup_docs", {"query": "share ideas", "item_id": "Q07"})
    assert len(first["passages"]) == 3 and set(first["passages"][0]) == {"chunk_id", "doc", "title",
                                                                        "page_or_section", "text"}
    assert t.run("search_gallup_docs", {"query": "more"})["passages"] == []


def test_sql_sandbox_cut_to_100_rows_and_errors_logged(tmp_path):
    t = tools(tmp_path, sql=lambda sql: {"rows": [{"year": 2026, "mean": 1.0}] * 500})
    assert t.run("sql_sandbox", {"sql": "SELECT year, mean FROM item_scores"})["row_count"] == 100
    t2 = tools(tmp_path, sql=lambda sql: {"error": "only SELECT is allowed"})
    assert "error" in t2.run("sql_sandbox", {"sql": "DELETE FROM item_scores"})
    assert t2.sql_log == [{"sql": "DELETE FROM item_scores", "rows": 0, "error": "only SELECT is allowed"}]


def test_handoff_is_recorded_for_the_app_and_go_to_sets_a_button(tmp_path):
    t = tools(tmp_path)
    assert t.run("request_handoff", {"target": "coach.adjust_kit", "instruction": "20 minutes"}) == {
        "available": True, "page": "Plan the meeting"}
    assert t.handoff == {"target": "coach.adjust_kit", "instruction": "20 minutes"}
    assert t.button == {"label": "Go to Plan the meeting", "page": "Plan the meeting"}
    assert t.run("request_handoff", {"target": "go_to", "instruction": "decision history"})["page"] == "Decision History"


def test_go_to_can_point_at_a_place_on_the_page(tmp_path):
    # user request 2026-11-17: the button jumps to the part of the page, e.g. the business goal dropdown
    t = tools(tmp_path)
    assert t.run("request_handoff", {"target": "go_to", "instruction": "Read the results", "place": "Business goal"}) == {
        "available": True, "page": "Read the results", "place": "Business goal"}
    assert t.button == {"label": "Go to Business goal", "page": "Read the results", "anchor": "part-goal"}
    # the place decides the page; an unknown place is ignored and the page button stays
    t.run("request_handoff", {"target": "go_to", "instruction": "Dashboard", "place": "Reminders"})
    assert t.button["page"] == "Track actions" and t.button["anchor"] == "part-reminders"
    t.run("request_handoff", {"target": "go_to", "instruction": "Score record", "place": "Nowhere"})
    assert t.button == {"label": "Go to Score record", "page": "Score record"}


def test_tool_specs_never_mention_a_team_id():
    import json
    text = json.dumps(ChatTools.specs())
    assert "team_id" not in text and "T006" not in text
    assert all("team" not in name for s in ChatTools.specs() for name in s["parameters"]["properties"])


def test_a_table_without_a_team_column_is_never_read(tmp_path):
    import sqlite3
    path = make_agent_db(tmp_path / "agent.db")
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE level_scores_x AS SELECT * FROM level_scores")
    con.execute("DROP TABLE level_scores")
    con.execute("CREATE TABLE level_scores (year INTEGER, level TEXT, mean REAL)")  # no team column
    con.execute("INSERT INTO level_scores VALUES (2026, 'teamwork', 4.8)")
    con.commit(); con.close()
    data = AgentData(path, "T006")
    assert "levels" not in data.tables and any("levels" in m for m in data.missing())
    assert data.rows("levels") == []


def test_tool_failures_return_errors_instead_of_crashing(tmp_path):
    t = tools(tmp_path)
    t.run("get_item", {"item_id": "Q07"})
    big = " * ".join(["2.7731"] * 400)
    assert "error" in t.run("calculate", {"expression": big})
    t.data.tables.pop("items"); t.data.cols.pop("items")  # as if agent.db had no item_scores table
    assert t.run("get_item", {"item_id": "Q07"}) == {"error": "tool failed"}


def test_table_only_when_asked_and_at_display_rounding(tmp_path):
    t = tools(tmp_path)
    t.run("list_items", {"limit": 2})
    assert t.last_table is None
    t.run("get_item", {"item_id": "Q07", "all_years": True, "show_table": True})
    assert t.last_table == [
        {"Year": 2025, "Item": "Q07", "Level": "teamwork", "Short name": "Opinions count", "Mean": "3.08",
         "Change": "−0.11", "Decline Indicator": False, "Percentile": "30", "Answers": "50", "Mean rank": "12",
         "Percentile rank": "11", "Combined rank": "11.5", "Role": "opportunity"},
        {"Year": 2026, "Item": "Q07", "Level": "teamwork", "Short name": "Opinions count", "Mean": "2.77",
         "Change": "−0.31", "Decline Indicator": True, "Percentile": "23", "Answers": "55", "Mean rank": "12",
         "Percentile rank": "12", "Combined rank": "12", "Role": "opportunity"}]
    assert not any("_" in k for row in t.last_table for k in row)


def test_latest_year_respects_the_demo_date(tmp_path):
    assert tools(tmp_path, max_year=2025).latest_year == 2025


# ---- found by the real-model run of 2026-11-30 (OPEN_ITEMS #104): the model copies what a tool gives it
def test_calculate_gives_the_number_as_it_is_shown(tmp_path):
    t = tools(tmp_path)
    t.run("compare", {"item_id": "Q07", "against_level": True})
    out = t.run("calculate", {"expression": "3.6431 - 2.7731"})
    assert out["result"] == "0.87"
    t.run("get_item", {"item_id": "Q02"})
    long = t.run("calculate", {"expression": "3.8412 - 2.7731"})
    assert long["result"] == "1.07" and long["exact"] == "1.0681"


def test_sql_response_rates_are_percentages(tmp_path):
    t = tools(tmp_path, sql=lambda sql: {"rows": [{"year": 2026, "response_rate": 0.8088}]})
    assert t.run("sql_sandbox", {"sql": "SELECT year, response_rate FROM overall"})["rows"] == [
        {"year": 2026, "response_rate": "80.9%"}]


def test_get_kpis_gives_the_change_from_the_year_before(tmp_path):
    import sqlite3
    path = make_agent_db(tmp_path / "k.db", schema="legacy")
    con = sqlite3.connect(path)
    con.executemany("INSERT INTO kpis VALUES ('T006', ?, 'customer_experience_score', ?, 'higher')", [(2025, 74.2), (2026, 71.8)])
    con.commit(); con.close()
    t = ChatTools(data=AgentData(path, "T006"), latest_year=2026)
    rows = t.run("get_kpis", {"metric": "customer experience"})["kpis"]
    assert [r.get("change") for r in rows] == [None, "−2.4"]
    from guard.chat_output import ChatCheckContext, Value, check_chat_answer
    ctx = ChatCheckContext(values=[Value(v.field, v.value) for v in t.values])
    assert check_chat_answer("Customer experience is 71.8, down 2.4 from 2025.", ctx) == []
    assert check_chat_answer("Customer experience is 71.8, up 2.4 from 2025.", ctx)


def test_asking_for_a_table_with_no_rows_says_there_is_none(tmp_path):
    t = tools(tmp_path, sql=lambda sql: {"rows": []})
    out = t.run("sql_sandbox", {"sql": "SELECT status FROM commitments", "show_table": True})
    assert t.last_table is None and "no table" in out["table"]


# ---- found by the holdout run of 2026-11-30 (OPEN_ITEMS #105)
@pytest.mark.parametrize("expression,ok", [
    ("(3.0836 + 2.7731) / 2", False), ("3.0836 / 2 + 2.7731 / 2", False), ("(3.0836 - -2.7731) / 2", False),
    ("(30 + 23.0) / 2", False), ("2.7731 - 3.0836", True), ("(2.7731 - 3.0836) / 3.0836 * 100", True),
    ("(2.7731 + 3.8412 + 4.2611) / 3", True),  # one year: several items of the same survey
])
def test_calculate_never_averages_one_year_with_another(tmp_path, expression, ok):
    t = tools(tmp_path)
    t.run("list_items", {"year": 2026})
    t.run("get_item", {"item_id": "Q07", "year": 2025})
    out = t.run("calculate", {"expression": expression})
    assert ("error" not in out) is ok, out
    if not ok:
        assert "each year" in out["error"]


def test_the_review_date_has_its_own_places(tmp_path):
    t = tools(tmp_path)
    t.run("request_handoff", {"target": "go_to", "place": "First review date"})
    assert t.button == {"label": "Go to First review date", "page": "Record what was agreed", "anchor": "part-first-review"}
    t.run("request_handoff", {"target": "go_to", "place": "Review date"})
    assert t.button == {"label": "Go to Review date", "page": "Track actions", "anchor": "part-review-date"}
    for step, page in ((2, "Record what was agreed"), (3, "Record what was agreed"), (4, "Track actions"), (5, "Track actions")):
        t.step = step  # whichever the model names, code picks the page where the date is now
        assert t.run("request_handoff", {"target": "go_to", "place": "Review date"})["page"] == page
        assert t.run("request_handoff", {"target": "go_to", "place": "First review date"})["page"] == page
