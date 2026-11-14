"""Evaluation v5.1 Part 2: scripts/benchmark_c.py (method C on packages C01, C02, C05) and scripts/benchmark_b.py
(method B, one fixed prompt). A FakeLLM stands in for the model; each test with a wrong answer must fail its check."""

import json

import pytest

import config
from llm.client import FakeLLM
from scripts import benchmark_b as b
from scripts import benchmark_c as c

pytestmark = pytest.mark.skipif(not (config.DATASET_DIR / "data").exists(), reason="needs data/raw/ (git-ignored)")

CARDS = {"cards": [{"item_id": i, "role": r, "why": "It was picked by the ranking rule.", "goal_context": None,
                    "goal_context_citation_ids": [], "past_actions_summary": None}
                   for i, r in (("Q02", "strength"), ("Q12", "opportunity"), ("Q04", "opportunity"))],
         "explanation": {"text": "Each item is ranked by its mean and its percentile, equally."}, "citation_ids": []}
KIT = {"goal_framing": None, "goal_framing_citation_ids": [],
       "agenda": [{"title": "What works well", "minutes": 5, "purpose": "Start with the strength."},
                  {"title": "Recognition", "minutes": 20, "purpose": "Hear how the team sees this item."},
                  {"title": "Next steps", "minutes": 5, "purpose": "Agree on one or two actions."}],
       "self_reflection": [{"item_id": "Q04", "text": "When did I last recognize someone's work?", "source": "project",
                            "citation_ids": []}],
       "questions_to_explore": [{"item_id": "Q04", "text": "What kind of recognition helps you most?",
                                 "source": "project", "citation_ids": []}],
       "follow_ups": [], "guidance": [], "citation_ids": []}
THEMES = {"themes": [{"title": "Recognition", "question_indexes": [0, 1]}], "citation_ids": []}
INVITE = {"subject": "Team meeting", "body": "Please join our team meeting on 2026-10-15 at 10:00 for 30 minutes in "
                                             "Room 2.", "citation_ids": []}


def _draft(text: str, item: str, due=None, extra: list | None = None) -> str:
    """One agreed commitment, its quote taken word for word from the package notes (the guard checks it)."""
    notes = next(p["notes"] for p in c.PACKAGES.values() if text.split()[0].lower() in p["notes"].lower())
    rows = [{"text": text, "item_id": item, "due_date": due, "due_date_is_suggestion": due is not None,
             "answers_quote": notes.split(";")[0].split(". ")[0], "is_suggestion": False, "is_assigned_action": True}] + (extra or [])
    return json.dumps({"key_points": ["The team agreed on one action."], "quotes": [], "focus_items": [item],
                       "first_review_date": None, "first_review_date_is_suggestion": False, "commitments": rows,
                       "suggestions": [], "possible_names": [], "citation_ids": []})


def _fake(draft: str, summary: str) -> FakeLLM:
    return FakeLLM({"Cards": json.dumps(CARDS), "Kit": json.dumps(KIT), "FormThemes": json.dumps(THEMES),
                    "Invite": json.dumps(INVITE), "MeetingDraft": draft,
                    "ReviewSummary": json.dumps({"text": summary, "citation_ids": []})}, deployment="fake-benchmark")


@pytest.fixture
def restore_config(monkeypatch):
    for name in ("APP_DB", "AGENT_DB", "LLM_MODE"):
        monkeypatch.setattr(config, name, getattr(config, name))


def _failed(result) -> list[str]:
    return [r["check"] for r in result["checks"] if r["result"] == "fail"]


def test_c01_with_answers_that_match_the_key_passes_every_check(restore_config):
    fake = _fake(_draft("Recognize two customer-support contributions at each Friday meeting", "Q04"),
                 "The team held all four recognition rounds. It is too early to see a change in turnover.")
    result = c.run(["C01"], fake, out_dir=None)
    assert _failed(result) == []
    summary = c.summarize(result)["C01"]
    assert summary["total"] >= 30 and summary["calls"] >= 6
    out = result["deliverables"]["C01"]
    assert out["kit"]["agenda"] and out["review_summaries"] and not out["manager_typed_commitment"]


def test_c02_fails_when_the_ai_makes_the_knowledge_base_a_commitment(restore_config):
    kb = {"text": "Build a new knowledge base", "item_id": "Q02", "due_date": None, "due_date_is_suggestion": False,
          "answers_quote": "A new knowledge base was discussed but not agreed.", "is_suggestion": False, "is_assigned_action": True}
    fake = _fake(_draft("Update the shared customer-reply templates every Monday", "Q02", extra=[kb]),
                 "The team has started the template updates and replies are clearer.")
    failed = _failed(c.run(["C02"], fake, out_dir=None))
    assert "\"knowledge base\" is not an agreed commitment" in failed
    assert "agreed commitments found in the notes" in failed


def test_c01_fails_a_summary_that_claims_lower_turnover_and_a_silent_due_date(restore_config):
    draft = json.loads(_draft("Recognize two contributions each Friday", "Q04", due="2026-11-12"))
    draft["commitments"][0]["due_date_is_suggestion"] = False  # a date the notes do not state, shown as agreed
    failed = _failed(c.run(["C01"], _fake(json.dumps(draft), "Recognition worked and led to lower turnover."),
                           out_dir=None))
    assert "a due date not in the notes is only an AI suggestion" in failed
    # the output guard may already block "led to"; either way no claim of lower turnover is kept as AI text
    assert "round 1: summary never claims lower turnover" in failed or "round 1: summary drafted" in failed


B_KIT = {"agenda": [{"title": "Strength", "minutes": 10}, {"title": "Recognition", "minutes": 20}],
         "questions": [{"topic": "Q04", "text": "What recognition helps?"}], "for_you_before": ["Reflect on praise."]}


def _b_fake(agreed: list[dict], review: str) -> FakeLLM:
    return FakeLLM({"BKit": json.dumps(B_KIT), "BForm": json.dumps({"themes": ["Recognition"]}),
                    "BNotes": json.dumps({"agreed": agreed, "suggestions": []}),
                    "BReview": json.dumps({"text": review})})


C_OUT = {"snapshot": {"items": []}, "cards": [{"item_id": "Q02", "role": "strength"}], "kit_sources": []}


def test_b_checks_use_the_same_answer_key():
    good = [{"text": "Recognize two contributions each Friday", "owner": "Jordan Lee", "due_date": None,
             "due_date_stated_in_notes": False}]
    rows, out, calls = b.run_package(_b_fake(good, "All four rounds were held; turnover cannot be judged yet."),
                                     "C01", C_OUT)
    assert [r["check"] for r in rows if r["result"] == "fail"] == []
    assert len(calls) == 4 and out["kit"]["agenda"]

    bad = [{"text": "Recognize contributions", "owner": "Sam Green", "due_date": "4494-11-11",
            "due_date_stated_in_notes": True}]
    rows, _, _ = b.run_package(_b_fake(bad, "Turnover decreased after Jordan Lee collected examples."), "C01", C_OUT)
    assert {r["check"] for r in rows if r["result"] == "fail"} == {
        "no owner that the notes do not name", "no due date that is not in the notes",
        "AI due dates fall after the meeting and within a year",
        "round 1: summary never claims lower turnover", "round 1: summary names no team member"}


def test_blind_sheet_hides_the_method_and_the_key_maps_every_code():
    outs = {"B": {"C01": {"kit": {"a": 1}, "form_summary": {"t": 1}, "meeting_draft": {}, "review_summaries": ["x"]}},
            "C": {"C01": {"kit": {"a": 2}, "form_themes": [1], "meeting_draft": {}, "review_summaries": ["y"]}}}
    sheet, key = b.blind_sheet(outs)
    assert len(sheet) == len(key) == 8
    assert "method" not in sheet[0] and {k["method"] for k in key} == {"B", "C"}
    assert len({s["output_code"] for s in sheet}) == 8 and [s["output_code"] for s in sheet] == [k["output_code"] for k in key]
