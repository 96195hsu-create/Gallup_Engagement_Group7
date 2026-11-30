"""Chat check (OPEN_ITEMS #101): a real number on the wrong item, and a real change in the wrong direction."""

import json
from decimal import Decimal as D

import pytest

from agents.orchestrator import values_from_json
from guard.chat_output import ChatCheckContext, Value, check_chat_answer
from tests.chat_fixtures import make_agent_db
from tools.chat_tools import AgentData, ChatTools

Q02 = [Value("mean", D("3.8412"), "Q02", "Materials and equipment"), Value("change", D("-0.1823"), "Q02"),
       Value("percentile", D(37), "Q02"), Value("combined_rank", D("10.5"), "Q02")]
Q07 = [Value("mean", D("2.7731"), "Q07", "Opinions count"), Value("change", D("-0.3105"), "Q07"),
       Value("percentile", D(23), "Q07"), Value("combined_rank", D(12), "Q07")]
Q12 = [Value("mean", D("4.2611"), "Q12", "Learn and grow"), Value("change", D("0.10"), "Q12"),
       Value("percentile", D(83), "Q12")]
OTHER = [Value("mean", D("3.9312")), Value("change", D("0.1105")), Value("result", D("1.07")),
         Value("kpi_value", D("71.8")), Value("kpi_value", D("74.2")), Value("kpi_change", D("-2.4"))]


def failures(text, values=None):
    return check_chat_answer(text, ChatCheckContext(values=values or Q02 + Q07 + Q12 + OTHER))


@pytest.mark.parametrize("text", [
    "Q02 is 2.77.",
    "Q02 is 2.77 and Q07 is 3.84.",
    "2.77 for Q02 and 3.84 for Q07.",
    "- Q02: 3.84\n- Q07: 4.26",
    "| Q02 | 4.26 |",
    "Materials and equipment is 2.77.",
    "Q02 is **2.77** this year.",
    "Q02 is at the 23rd percentile (Synthetic Benchmark).",
    "Q02 changed by 0.31.",
])
def test_a_number_of_another_item_is_rejected(text):
    assert any("not a value of" in f for f in failures(text)), text


@pytest.mark.parametrize("text", [
    "Q02 rose 0.18.", "Q02 is 3.84, up 0.18 from 2025.", "Q02 is 3.84 (+0.18).", "Q02 had a 0.18 increase.",
    "Q02 went up by 0.18 points.", "Q02 improved by **0.18**.", "Q12 fell 0.10.", "Q12 is 4.26, a drop of 0.10.",
    "Overall engagement is 3.93, down 0.11.", "Customer experience rose 2.4 points.",
    "Q02 fell from 3.84 to 4.02.", "Customer experience rose from 74.2 to 71.8.",
])
def test_a_change_in_the_wrong_direction_is_rejected(text):
    values = Q02 + Q07 + Q12 + OTHER + [Value("mean", D("4.0235"), "Q02")]
    assert any("direction" in f for f in failures(text, values)), text


@pytest.mark.parametrize("text", [
    "Q02 is 3.84 this year, down 0.18 from 2025, at the 37th percentile (Synthetic Benchmark).",
    "Q02 is 3.84 and Q07 is 2.77.", "3.84 for Q02 and 2.77 for Q07.", "Q02 is 3.84 versus 2.77 for Q07.",
    "Q12, Q07 and Q02 are 4.26, 2.77 and 3.84.", "Compared with Q12, Q02 is 3.84.", "Q02 (3.84) is above Q07 (2.77).",
    "Q02 is 3.84, below the overall 3.93.", "Q07 is 1.07 below Q02.", "Q02 fell 0.18 and Q12 rose 0.10.",
    "Q02 changed by -0.18.", "Q02's change is −0.18, so it has the Decline Indicator (0.15 or more).",
    "Q02 and Q07 are the 2 lowest.", "Q02 has a combined rank of 10.5.", "Overall engagement rose 0.11 to 3.93.",
    "Customer experience fell from 74.2 to 71.8, down 2.4.", "Customer experience is 71.8, worse by 2.4.",
    "Q02 did not rise 0.18; it fell 0.18.", "It rose between 2024 and 2026.", "It went up from 2024 to 2026.",
    "Q02 dropped from 4.02 to 3.84.", "Q02 (change −0.18) dropped.",
])
def test_correct_answers_pass(text):
    values = Q02 + Q07 + Q12 + OTHER + [Value("mean", D("4.0235"), "Q02")]
    assert [f for f in failures(text, values) if "direction" in f or "not a value of" in f or "does not match" in f] == \
        ([f for f in failures(text, values) if "number 2 " in f]), text


def test_the_tools_say_which_item_a_number_belongs_to(tmp_path):
    t = ChatTools(data=AgentData(make_agent_db(tmp_path / "agent.db"), "T006"), latest_year=2026)
    t.run("list_items", {"year": 2026})
    assert {v.item for v in t.values if v.value == D("3.8412")} == {"Q02"}
    assert "Materials and equipment" in {v.name for v in t.values}
    n = len(t.values)
    t.run("get_levels_overall", {"year": 2026})
    assert {v.item for v in t.values[n:]} == {None}


def test_earlier_turns_keep_the_item_and_old_rows_still_load():
    old = values_from_json(json.loads('[{"field": "mean", "value": "3.84"}]'))[0]
    new = values_from_json(json.loads('[{"field": "mean", "value": "3.84", "item": "Q02", "name": "X"}]'))[0]
    assert old.item is None and (new.item, new.name) == ("Q02", "X")


# ---- found by the real-model run of 2026-11-30 (OPEN_ITEMS #104)
@pytest.mark.parametrize("text,bad", [
    ("Q02 was 4.02, up 0.00 from 2024.", True), ("Q02 fell by 0.00.", True),
    ("Q02 was 4.02, no change from 2024.", False), ("Q02 was 4.02 (change 0.00).", False),
])
def test_a_change_shown_as_zero_is_not_a_rise_or_a_fall(text, bad):
    values = [Value("mean", D("4.0235"), "Q02"), Value("change", D("0.0012"), "Q02")]
    assert any("no change" in f for f in failures(text, values)) is bad


@pytest.mark.parametrize("text,bad", [
    ("You can also look at the team's answers from the survey to see what people said in their own words.", True),
    ("Read the survey comments to see why.", True),
    ("The survey has no written comments.", False),
    ("There aren’t any survey comments to read here.", False), ("There aren't any survey comments.", False),
    ("The team's answers on the form are grouped by topic.", False),
    ("Survey scores don't tell us why they changed.", False),
    ("Ask the team to explain the survey result in their own words.", False),
])
def test_the_survey_has_no_written_answers(text, bad):
    assert any("written answers" in f for f in failures(text)) is bad


def test_a_calculated_number_may_be_written_exactly_when_it_is_short():
    values = [Value("result", D("5.4")), Value("result", D("0.868"))]
    assert not failures("It is 5.4.", values) and not failures("It is 5.40.", values)
    assert not failures("It is 0.87.", values) and failures("It is 0.868.", values)
