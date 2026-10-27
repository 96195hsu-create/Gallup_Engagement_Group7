"""Results Analysis card_rationales (SPEC 7.2): offline, no database, no live model."""

import pytest

from agents import results_analysis as ra
from agents.schemas import Card, Cards
from core.agent_runner import ModeResult
from guard.output import GuardContext

VIEW = {"picks": [
    {"item_id": "Q07", "role": "opportunity", "level": "teamwork", "manager_driven": False, "r_mean": 12, "r_pct": 12,
     "combined": 12, "decided_by": "no_tie", "tied_with": [], "decline_flag": True},
    {"item_id": "Q12", "role": "strength", "level": "growth", "manager_driven": False, "r_mean": 1, "r_pct": 2.5,
     "combined": 1.75, "decided_by": "no_tie", "tied_with": [], "decline_flag": False},
    {"item_id": "Q02", "role": "opportunity", "level": "basic", "manager_driven": False, "r_mean": 10, "r_pct": 11,
     "combined": 10.5, "decided_by": "no_tie", "tied_with": [], "decline_flag": True},
]}
CHUNKS = [{"chunk_id": "d01-p1-1", "doc": "d01", "title": "Hierarchy", "page_or_section": 1, "text": "Teamwork.",
           "score": 2.0}]


def good_cards(**overrides):
    def card(i, role, why):
        return Card(item_id=i, role=role, why=why, goal_context=None, goal_context_citation_ids=[],
                    past_actions_summary=None)
    data = dict(cards=[card("Q12", "strength", "Q12 has the best combined rank (1.75)."),
                       card("Q07", "opportunity", "Q07 has the lowest combined rank (12)."),
                       card("Q02", "opportunity", "Q02 has the second-lowest combined rank (10.5).")],
                explanation={"text": "The two ranks count equally."}, citation_ids=[])
    data.update(overrides)
    return Cards(**data)


def test_picks_are_in_card_order_with_placeholders_and_rank_text():
    picks = ra.picks_from_view(VIEW)
    assert [(p["item_id"], p["role"]) for p in picks] == [("Q12", "strength"), ("Q07", "opportunity"),
                                                          ("Q02", "opportunity")]
    assert picks[0]["r_pct"] == "2.5" and picks[0]["combined"] == "1.75" and picks[1]["combined"] == "12"
    assert picks[2]["mean"] == "{{Q02.mean}}" and picks[2]["percentile"] == "{{Q02.percentile}}"
    assert "3.84" not in str(picks)  # numbers reach the model only as placeholders


def test_ranking_result_shape_is_accepted():
    view = {"strength": {"item_id": "Q12"}, "opportunities": [{"item_id": "Q07"}, {"item_id": "Q02"}]}
    assert [(p["item_id"], p["role"]) for p in ra.picks_from_view(view)] == [
        ("Q12", "strength"), ("Q07", "opportunity"), ("Q02", "opportunity")]


def test_call_contract_and_model_result_passes_through():
    calls = []
    ctx = GuardContext(mode="card_rationales", allowed_chunks={"d01-p1-1": "Teamwork."})
    history = [{"item_id": "Q07", "what_was_done": "Monthly forum", "decided_on": "2025-03", "team_view": "neutral",
                "recorded_team_mean": 3.1, "recorded_org_mean": 3.9, "owner_role": "Manager",
                "situation": "team 3.44 vs organization 3.75", "notes": "Priya ran it"},
               {"item_id": "Q05", "what_was_done": "Other item"}]

    def call(*args):
        calls.append(args)
        return ModeResult(good_cards(), "model")

    result = ra.card_rationales(call, ranking_view=VIEW, goal_label="Customer experience score", chunks=CHUNKS,
                                decision_history=history, ctx=ctx)
    agent, mode, schema, payload, passed_ctx = calls[0]
    assert (agent, mode, schema, passed_ctx) == ("results_analysis", "card_rationales", Cards, ctx)
    assert payload["goal"] == "Customer experience score"
    assert [p["item_id"] for p in payload["picks"]] == ["Q12", "Q07", "Q02"]
    assert "score" not in payload["chunks"][0]
    assert payload["history"] == [{"item_id": "Q07", "what_was_done": "Monthly forum", "decided_on": "2025-03",
                                   "assessment_at_the_time": "neutral"}]  # allow-list: no scores, notes or owners
    assert result.source == "model" and result.output == good_cards()


@pytest.mark.parametrize("error", ["MODEL_UNAVAILABLE", "GUARD_FAILED", "CONTENT_FILTERED"])
def test_runner_fallback_gives_fixed_sentence_on_the_right_cards(error):
    result = ra.card_rationales(lambda *a: ModeResult(None, "fallback", error), ranking_view=VIEW, goal_label=None,
                                chunks=[], decision_history=[], ctx=GuardContext(mode="card_rationales"))
    assert result.source == "fallback" and result.error == error
    assert [(c.item_id, c.role) for c in result.output.cards] == [("Q12", "strength"), ("Q07", "opportunity"),
                                                                 ("Q02", "opportunity")]
    assert all(c.why == ra.CARD_FALLBACK_TEXT and c.goal_context is None for c in result.output.cards)
    assert result.output.explanation is None  # SPEC 7.2: no explanation in the fallback


@pytest.mark.parametrize("bad", [
    lambda: good_cards(cards=list(reversed(good_cards().cards))),  # order changed
    lambda: good_cards(cards=[good_cards().cards[0].model_copy(update={"role": "opportunity"}), *good_cards().cards[1:]]),
    lambda: good_cards(cards=[good_cards().cards[0].model_copy(update={"goal_context": "Linked to customers."}),
                              *good_cards().cards[1:]]),  # goal context without a citation
    lambda: good_cards(citation_ids=["d09-p1-1"]),  # citation not retrieved
    lambda: good_cards(cards=[good_cards().cards[0].model_copy(update={"why": "Q12 ranks 1.75; Q10 is at 6.75."}),
                              *good_cards().cards[1:]]),  # a rank that is not one of the picks
    lambda: good_cards(explanation={"text": "Q10 sits at 6.75."}),
])
def test_contract_failures_use_the_fallback(bad):
    result = ra.card_rationales(lambda *a: ModeResult(bad(), "model"), ranking_view=VIEW, goal_label=None,
                                chunks=CHUNKS, decision_history=[], ctx=GuardContext(mode="card_rationales"))
    assert result.source == "fallback" and result.error.startswith("GUARD_FAILED")
    assert all(c.why == ra.CARD_FALLBACK_TEXT for c in result.output.cards)


def test_no_ranking_means_no_model_call():
    def call(*args):
        pytest.fail("no ranking must not reach the model")
    result = ra.card_rationales(call, ranking_view={"picks": []}, goal_label=None, chunks=[], decision_history=[],
                                ctx=GuardContext(mode="card_rationales"))
    assert result.source == "fallback" and result.error == "NO_RANKING" and result.output.cards == []


def test_card_chunks_retries_without_item_filter_and_deduplicates():
    seen = []

    def search(query, item_id=None, k=3, **kw):
        seen.append((query, item_id))
        if item_id == "Q07":
            return [{"chunk_id": "d01-p1-1", "text": "Teamwork."}]  # only one passage -> retry
        return [{"chunk_id": "d01-p1-1", "text": "Teamwork."}, {"chunk_id": "d03-p2-1", "text": "Ask the team."}]

    chunks = ra.card_chunks(ra.picks_from_view(VIEW), search, {"Q07": "My opinions seem to count"}, k=3)
    assert ("My opinions seem to count teamwork", None) in seen
    assert sorted(c["chunk_id"] for c in chunks) == ["d01-p1-1", "d03-p2-1"]


def test_prompt_file_has_version_and_must_not():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[2] / "spec" / "prompts" / "results_analysis" / "card_rationales.md").read_text()
    assert text.splitlines()[0] == "version: 1" and "## Must not" in text and "{{Q07.percentile}}" in text
