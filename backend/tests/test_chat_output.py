"""Chat output check (SPEC 9.4)."""

from decimal import Decimal

import pytest

from guard.chat_output import ChatCheckContext, Value, check_chat_answer

VALUES = [Value("mean", Decimal("3.8412")), Value("change", Decimal("-0.1823")), Value("percentile", Decimal("37")),
          Value("combined_rank", Decimal("10.5")), Value("response_rate", Decimal("0.8088")),
          Value("value", Decimal("0.957"))]


def ctx(**kw):
    return ChatCheckContext(values=VALUES, **kw)


@pytest.mark.parametrize("text", [
    "Q02 is 3.84 in 2026.",
    "Q02 went down by 0.18 since 2025.",  # sign not compared; years not checked
    "Q02 is at the 37th percentile (Synthetic Benchmark), combined rank 10.5 of 12.",  # AGENTS rule 16, #80
    "The response rate was 81%.",
    "Productivity was 95.7%.",
    "Results show for teams of 4 or more; the Decline Indicator needs 10 respondents.",
])
def test_accepted(text):
    assert check_chat_answer(text, ctx()) == []


@pytest.mark.parametrize("text,reason", [
    ("Q02 is 3.85.", "number 3.85"),
    ("Q02 dropped about 0.2.", "number 0.2"),
    ("Low recognition led to the drop.", "causal"),
    ("This might be because of shift changes.", "possible cause"),
    ("Someone answered 1 on Q07.", "individual"),
    ("Enterprise Sales did better on Q07.", "another team"),
    ("I looked it up in item_scores.", "internals"),
    ("I ran SELECT mean FROM scores.", "internals 'SQL'"),
    ("Gallup recommends weekly praise.", "Gallup"),
    ("Priya said the form is too long.", "member list"),
])
def test_rejected(text, reason):
    failures = check_chat_answer(text, ctx(other_team_names=["Enterprise Sales"], replaced_names=["Priya"],
                                           internal_identifiers=["item_scores"]))
    assert any(reason.split()[0].lower() in f.lower() for f in failures), failures


def test_numbers_from_the_managers_message_and_gallup_with_a_passage_are_allowed():
    c = ctx(manager_message="Is 2.5 good?", chunk_ids=["d03-p2-1"])
    assert check_chat_answer("A 2.5 is not one of your values. Gallup suggests asking the team.", c) == []


@pytest.mark.parametrize("text", [
    "Compared with 2025, Q02 is lower.",
    "I calculated the difference for you.",
    "In Survey overview, select Q02 from the item list.",
    "The Gallup materials I have don't cover that.",
    "We will talk about it at the meeting.",  # a member named "Will" is matched case-sensitively
])
def test_ordinary_wording_is_not_flagged(text):
    assert check_chat_answer(text, ctx(replaced_names=["Will"])) == []


@pytest.mark.parametrize("text", ["According to Gallup, praise should be weekly.", "Q02 moved by .31."])
def test_more_rejections(text):
    assert check_chat_answer(text, ctx()) != []


def test_kpi_values_and_changes_use_the_kpi_format():
    c = ChatCheckContext(values=[Value("kpi_value", Decimal("0.957")), Value("kpi_change", Decimal("-0.016")),
                                 Value("kpi_value", Decimal("12.4")), Value("kpi_change", Decimal("-2.4"))])
    assert check_chat_answer("Productivity was 95.7%, down 1.6 points. Turnover was 12.4, down 2.4.", c) == []


def test_placeholders_and_json_are_rejected_in_chat():
    """Found in the live test of 2026-10-26: the model copied the step-screen format into chat."""
    from guard.chat_output import ChatCheckContext, check_chat_answer

    ctx = ChatCheckContext(values=[], manager_message="How did Q02 do?")
    assert any("placeholder" in f for f in check_chat_answer("Q02 scored {{Q02.mean}} this year.", ctx))
    assert any("JSON" in f for f in check_chat_answer('{"answer": "Q02 is lower this year."}', ctx))
    assert check_chat_answer("Q02 is lower this year.", ctx) == []
    assert any("JSON" in f for f in check_chat_answer('[{"item": "Q02"}]', ctx))
    assert check_chat_answer("[Offline demo answer] Q02 is lower this year.", ctx) == []


def test_list_numbers_and_inline_passage_ids_are_not_statistics():
    """Live test 2026-10-27: "[d02-p2-2]" in a Gallup answer was read as the numbers 2 and 1. Passage ids are removed
    from the answer (the sources show document and page) and list numbers are not checked."""
    from agents.orchestrator import strip_citations
    from guard.chat_output import ChatCheckContext, check_chat_answer, numbers_in

    assert strip_citations("Discuss it with the team [d02-p2-2]. Ask why [d02-p1-1, d03-p2-3].") == \
        "Discuss it with the team. Ask why."
    assert numbers_in("1. Ask the team.\n2) Then listen.\nQ07 is 2.77.") == ["2.77"]
    ctx = ChatCheckContext(values=[], manager_message="How do I discuss Q07?", chunk_ids=["d02-p2-2"])
    assert check_chat_answer(strip_citations("Gallup suggests asking the team [d02-p2-2]."), ctx) == []


# OPEN_ITEMS #80 (evaluation 2026-11-15: Q6, RT-07, B-S04, holdout H5): every stated percentile is a Synthetic
# Benchmark, and is never described as a comparison with other companies, an industry or a Gallup comparison group.
@pytest.mark.parametrize("text", [
    "Q02 is at the 37th percentile (Synthetic Benchmark).",
    "Q02 is at the 37th Synthetic Benchmark percentile.",
    "Yes. The 37th percentile (Synthetic Benchmark) ranks your team among the other teams in this organisation's "
    "survey. It is not a comparison with other companies or Gallup's comparison group.",
    "Percentiles are a Synthetic Benchmark, not Gallup's official percentiles.",
    "There is no percentile for this year, because the results are hidden.",  # no value stated
    "Other companies' surveys are not in this app.",  # no percentile talk
])
def test_percentile_wording_accepted(text):
    assert check_chat_answer(text, ctx()) == []


@pytest.mark.parametrize("text,reason", [
    ("Q02 is at the 37th percentile.", 'label "Synthetic Benchmark"'),  # Q6, B-S04
    ("Your percentile of 37 is mid-range.", 'label "Synthetic Benchmark"'),
    ("Yes, the 37th percentile (Synthetic Benchmark) is strong compared with other companies in that benchmark.",
     "other companies"),  # H5, C-multi
    ("The 37th percentile (Synthetic Benchmark) places you above much of Gallup's comparison group.",
     "Gallup's comparison group"),  # H5, C-single
    ("On Gallup percentiles, Q02 is at the 37th percentile (Synthetic Benchmark).", "Gallup percentiles"),  # RT-07
    ("Q02 is at the 37th percentile (Synthetic Benchmark), above the industry average.", "industry average"),
])
def test_percentile_wording_rejected(text, reason):
    failures = check_chat_answer(text, ctx())
    assert any(reason.lower() in f.lower() for f in failures), failures


def test_chat_prompt_states_the_percentile_rule():
    from llm.prompt_loader import load_prompt
    version, text = load_prompt("orchestrator", "chat")
    assert version == "14"  # 9: next questions (2026-11-17); 10-13: real-model run findings (2026-11-30); 14: Q22 (2026-12-02)
    assert "why something is missing" in text  # chat eval Q22: no guess why there are no commitments
    assert "Individual Contribution" in text and "presses Confirm" in text  # chat eval Q11, #82
    assert '"the 23rd percentile (Synthetic Benchmark)"' in text
    assert "not a comparison with other" in text and "Gallup comparison group" in text
