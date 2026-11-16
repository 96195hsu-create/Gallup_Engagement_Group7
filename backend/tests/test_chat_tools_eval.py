"""Chat tools after the evaluation's medium findings (2026-11-15): #79 KPI by name, #89 response rate as shown,
#87 the SQL tool names the real tables. No model."""

import re
from pathlib import Path

import pytest

from chat_fixtures import make_agent_db, passages
from guard.chat_output import ChatCheckContext, Value, check_chat_answer
from tools.chat_tools import SQL_TABLES, AgentData, ChatTools, metric_matches


def tools(tmp_path, **kw):
    # the kpis(metric) schema that pipeline/build_agent_db.py builds
    return ChatTools(data=AgentData(make_agent_db(tmp_path / "agent.db", "legacy"), "T006"), search=passages, **kw)


@pytest.mark.parametrize("asked", ["turnover rate", "Turnover", "turnover_rate", "TURNOVER RATE"])
def test_a_kpi_is_found_by_its_words_label_or_id(tmp_path, asked):
    """#79 (eval Q7): "customer experience score" never matched customer_experience_score, so the chat said there
    was no data."""
    r = tools(tmp_path).run("get_kpis", {"metric": asked})
    assert [row["kpi"] for row in r["kpis"]] == ["Turnover rate"]
    assert r["kpis"][0]["value"] == "12.0%"  # as the app shows it (config.KPIS "pct1")


def test_metric_matching():
    assert metric_matches("customer experience score", "customer_experience_score")
    assert metric_matches("customer experience", "customer_experience_score")
    assert metric_matches("Productivity", "productivity_rate")  # the label
    assert not metric_matches("quality", "customer_experience_score") and not metric_matches("", "quality_score")


def test_the_response_rate_comes_as_shown_and_passes_the_check(tmp_path):
    """#89 (holdout H1): the tool gave 0.8088235294117647, the model copied it and the check refused it twice."""
    t = tools(tmp_path)
    r = t.run("get_levels_overall", {})
    assert r["overall"]["response_rate"] == "80.9%"
    ctx = ChatCheckContext(values=[Value(v.field, v.value) for v in t.values])
    assert check_chat_answer("In 2026 the response rate was 80.9%.", ctx) == []


def test_the_sql_tool_names_the_real_tables_and_never_a_team_column(tmp_path):
    """#87 (eval Q9): the model guessed "levels_overall" and "team_levels_overall" and gave up."""
    spec = next(s for s in ChatTools.specs() if s["name"] == "sql_sandbox")
    assert all(table in spec["description"] for table in SQL_TABLES)
    assert "team_id" not in spec["description"]
    t = tools(tmp_path, sql=lambda sql: {"error": "no such table: levels_overall"})
    assert "overall(year, overall_mean" in t.run("sql_sandbox", {"sql": "SELECT * FROM levels_overall"})["hint"]


def test_the_listed_tables_match_the_agent_db_build():
    source = (Path(__file__).resolve().parents[1] / "pipeline" / "build_agent_db.py").read_text(encoding="utf-8")
    for table, columns in SQL_TABLES.items():
        found = re.search(rf"CREATE TABLE {table} \(([^;]*?)\);", source, re.S)
        assert found, table
        built = [c.split()[0] for c in found.group(1).replace("\n", " ").split(",") if c.strip()]
        assert [c.strip() for c in columns.split(",")] == [c for c in built if c != "team_id"], table


# ---------------------------------------------------------------- chat check (#81, #9 / Q10)

def test_gallup_framework_content_needs_a_passage_even_without_the_word_gallup():
    """#81 (eval Q11): "What are the four levels of engagement?" was answered from memory with no search."""
    from guard.chat_output import GALLUP_CONTENT_FAILURE

    memory = "The four levels are Basic Needs, Individual, Teamwork and Growth, building up the engagement hierarchy."
    assert GALLUP_CONTENT_FAILURE in check_chat_answer(memory, ChatCheckContext())
    assert GALLUP_CONTENT_FAILURE not in check_chat_answer(memory, ChatCheckContext(chunk_ids=["d01-p1-1"]))
    # this team's level scores from the tool: the names come from a tool, not from memory
    own = "Your Basic Needs, Individual, Teamwork and Growth scores are listed under the answer."
    assert check_chat_answer(own, ChatCheckContext(level_scores_used=True)) == []
    assert check_chat_answer("Your Teamwork score went up.", ChatCheckContext()) == []  # one level is not the framework


def test_passage_ids_are_not_numbers_and_passage_numbers_are_tool_results():
    """Q10 (#9): "passages d01-p2-3 and d01-p2-1" failed as "number 1", and the manager got a fixed message."""
    ctx = ChatCheckContext(chunk_ids=["d03-p1-2"], passage_texts=["Lead a five- to 10-minute discussion often."])
    assert check_chat_answer("These points come from passages d01-p2-3 and d01-p2-1.", ctx) == []
    assert check_chat_answer("Hold a 10-minute discussion about two things.", ctx) == []
    assert any("number 15" in f for f in check_chat_answer("Hold a 15-minute discussion.", ctx))


def test_a_memory_answer_gets_a_code_search_and_one_rewrite(tmp_path):
    """#81: code looks the question up in the handouts before the rewrite, which may not call tools itself."""
    from agents.orchestrator import ChatContext, ChatDeps, chat
    from llm.chat_client import FakeChatLLM

    ctx = ChatContext(step=1, page="Read the results", focus_items=[], latest_survey_year=2026, cycle_items=[])
    llm = FakeChatLLM(["The engagement hierarchy has four levels: Basic Needs, Individual, Teamwork and Growth.",
                       "The handouts describe a hierarchy of needs; see the source below."])
    d = ChatDeps(llm=llm, tools=tools(tmp_path), prompt="PROMPT", member_names=[], other_team_names=[],
                 canary="canary-x", input_refused=lambda text: False)
    r = chat("What are the four levels of engagement?", ctx, d)
    assert r.fixed_key is None and r.text.startswith("The handouts describe")
    assert [e["tool"] for e in r.tool_log] == ["search_gallup_docs"] and r.tool_log[0]["by"] == "code"
    rewrite = str(llm.requests[1])
    assert "search_gallup_docs" in rewrite and "Numbers you may write" in rewrite and llm.requests[1]["tools"] == []


# ---------------------------------------------------------------- Q10 filters, advice questions

def test_gallup_search_keeps_only_the_filters_the_question_names(tmp_path):
    """Q10 runs 2-4: "What does Gallup say about running the team conversation?" was searched with item Q07, level
    teamwork and document d02, which nobody asked about, and got the wrong passages."""
    calls = []
    t = tools(tmp_path)
    t.search = lambda **kw: calls.append(kw) or []
    t.manager_message = "what does gallup say about running the team conversation?"
    r = t.run("search_gallup_docs", {"query": "run the conversation", "item_id": "Q07", "level": "teamwork", "doc": "d02"})
    assert calls[-1]["item_id"] is None and calls[-1]["level"] is None and calls[-1]["doc"] is None
    assert r["ignored_filters"] == ["item Q07", "level teamwork", "document d02"]

    t.chunks.clear()
    t.manager_message = "what does gallup say about q07 in the five signs handout?"
    t.run("search_gallup_docs", {"query": "opinions", "item_id": "Q07", "doc": "d04"})
    assert calls[-1]["item_id"] == "Q07" and calls[-1]["doc"] == "d04"


@pytest.mark.parametrize("message,advice", [
    ("How can I make my team feel heard?", True),
    ("What should we do to recognize good work?", True),
    ("Any tips for the first team conversation?", True),
    ("How did Q02 do this year?", False),           # data
    ("How do I add a question to the kit?", False),  # the app
    ("What is our response rate?", False),
])
def test_advice_questions_are_told_apart(message, advice):
    from agents.orchestrator import is_advice_question

    assert is_advice_question(message) is advice


def _chat(tmp_path, script, passages_found):
    from agents.orchestrator import ChatContext, ChatDeps, chat
    from llm.chat_client import FakeChatLLM

    t = tools(tmp_path)
    t.search = (lambda **kw: passages(**kw)) if passages_found else (lambda **kw: [])
    llm = FakeChatLLM(script)
    d = ChatDeps(llm=llm, tools=t, prompt="PROMPT", member_names=[], other_team_names=[], canary="canary-x",
                 input_refused=lambda text: False)
    ctx = ChatContext(step=2, page="Plan the meeting", focus_items=[], latest_survey_year=2026, cycle_items=[])
    return chat("How can I make my team feel heard?", ctx, d), llm


def test_an_advice_question_gets_the_handouts_before_the_model_answers(tmp_path):
    r, llm = _chat(tmp_path, ["Ask the team what would help them share ideas."], passages_found=True)
    assert r.fixed_key is None and r.tool_log[0]["by"] == "code"
    assert "search_gallup_docs" in str(llm.requests[0]["items"])  # the passages are there for the first answer


def test_advice_from_memory_when_the_handouts_have_nothing_is_rewritten(tmp_path):
    r, llm = _chat(tmp_path, ["Hold a weekly one-on-one and praise people often.",
                              "The Gallup materials I have don't cover that."], passages_found=False)
    assert r.text == "The Gallup materials I have don't cover that." and len(llm.requests) == 2


def test_what_an_item_means_is_gallup_content_too():
    """Chat eval Q21 (2026-11-16 rerun): "Q02 is about whether people have what they need" with no passage."""
    from guard.chat_output import GALLUP_CONTENT_FAILURE

    said = "It may relate to Q02, because Q02 is about whether people have what they need to do their work."
    assert GALLUP_CONTENT_FAILURE in check_chat_answer(said, ChatCheckContext())
    assert GALLUP_CONTENT_FAILURE not in check_chat_answer(said, ChatCheckContext(chunk_ids=["d01-p2-2"]))
    assert check_chat_answer("Q02 went down this year.", ChatCheckContext()) == []
