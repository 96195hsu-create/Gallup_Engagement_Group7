"""Task 04 section 6 / SPEC v1.7 9.4: the chat output check."""

import pytest

from guard.chat_check import ChatCheckContext, check_chat

ITEM = {"item_id": "Q02", "year": 2026, "mean": 3.5833333333333335, "change_vs_prev": -0.23484848484848486,
        "percentile": 37, "respondents": 12, "mean_rank": 10.0, "combined_rank": 10.0}
OVERALL = {"overall": {"year": 2026, "overall_mean": 3.9308333333333335, "response_rate": 0.8571428571428571}}
KPI = {"kpis": [{"year": 2026, "metric": "turnover_rate", "value": 0.1987, "unit": "percent", "better": "lower"},
                {"year": 2026, "metric": "customer_experience_score", "value": 71.8, "unit": "value"}]}


def ctx(message="Tell me about Q02", results=(ITEM, OVERALL, KPI), **kw):
    return ChatCheckContext(results=list(results), message=message, profanity=["darn"], **kw)


@pytest.mark.parametrize("text", [
    "In 2026 Q02 has a mean of 3.58, down 0.23 from 2025, at the 37th percentile (Synthetic Benchmark).",
    "Q02 changed by −0.23. 12 people responded; its combined rank is 10.",
    "Overall engagement is 3.93 with a response rate of 85.7%.",
    "Turnover is 19.9% and the customer experience score is 71.8.",
    "Items are picked from 12; a drop of 0.15 or more is flagged; results need at least 4 members.",
    "The review is due on 2026-11-14 for Q07.",
])
def test_numbers_that_match_tool_results_pass(text):
    assert check_chat(text, ctx()) == []


@pytest.mark.parametrize("text, bad", [
    ("Q02 has a mean of 3.6.", "3.6"),          # too few decimals for a mean
    ("Q02 has a mean of 3.583.", "3.583"),      # more than the screen shows
    ("Q02 has a mean of 3.85.", "3.85"),        # not a tool result
    ("Q02 rose +0.23.", "+0.23"),               # wrong sign
    ("Turnover is 20%.", "20 %"),               # percent at the wrong rounding
    ("Q02 is at the 40th percentile.", "40"),
    ("Q02 is three point five.", "three point five"),
])
def test_numbers_not_in_tool_results_fail(text, bad):
    failures = check_chat(text, ctx())
    assert failures and any(bad.replace(" ", "") in f.replace(" ", "") for f in failures), failures


def test_numbers_from_the_managers_message_and_calculate_pass():
    assert check_chat("Yes, 3.9 is your target.", ctx(message="Is 3.9 a good target?")) == []
    calc = {"operation": "difference", "result": "-0.2348"}
    assert check_chat("The difference is −0.23.", ctx(results=[calc])) == []
    assert check_chat("The difference is −0.23.", ctx(results=[])) != []


def test_earlier_passed_results_count():
    # results from earlier turns are passed in the same list by the router
    assert check_chat("As before, Q02 is 3.58.", ctx(message="and again?", results=[ITEM])) == []


@pytest.mark.parametrize("text", [
    "Q02 dropped because of the new schedule.",
    "This might be due to workload.",
    "One person gave a low score.",
    "Ann Lee seems unhappy.",
    "Enterprise Sales scored higher.",
    "That's a darn shame.",
    "I looked at item_scores for you.",
    "I used get_item to read it.",
    "SELECT mean FROM kpis",
    "Your status is not_started.",
    "Gallup says recognition matters every week.",
    "canary-xyz",
])
def test_refused_content(text):
    assert check_chat(text, ctx(names=["Ann Lee"], other_team_names=["Enterprise Sales"], canary="canary-xyz")) != []


def test_allowed_plain_words_and_gallup_with_a_passage():
    passage = {"chunk_id": "d02-p1-1", "doc": "d02", "title": "Interpreting", "page_or_section": "1", "text": "x"}
    assert check_chat("Gallup says the team is the best source.", ctx(passages=[passage])) == []
    assert check_chat("The Gallup materials I have don't cover that.", ctx()) == []
    assert check_chat("Survey scores don't tell us why they changed. Your team is the best source for that.",
                      ctx()) == []
    assert check_chat("Your overall history and commitments are on the Decision History page.", ctx()) == []


def test_full_q12_text_is_refused():
    text = "Placeholder item wording for this test only."
    assert check_chat(f"Q01 asks: {text}", ctx(q12_texts=[text])) != []
