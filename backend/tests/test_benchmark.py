"""Evaluation v5.1 Part 2: scripts/benchmark_c.py (method C on packages C01-C06) and scripts/benchmark_b.py
(method B, one fixed prompt). A FakeLLM stands in for the model; each test with a wrong answer must fail its check."""

import json
from fractions import Fraction

import pytest

import config
from llm.client import FakeLLM
from scripts import benchmark_b as b
from scripts import benchmark_c as c
from scripts import benchmark_scores as s

pytestmark = pytest.mark.skipif(not (config.DATASET_DIR / "data").exists(), reason="needs data/raw/ (git-ignored)")

CARDS = {"cards": [{"item_id": i, "role": r, "why": "It was picked by the ranking rule.", "goal_context": None,
                    "goal_context_citation_ids": [], "past_actions_summary": None}
                   for i, r in (("Q02", "strength"), ("Q12", "opportunity"), ("Q04", "opportunity"))],
         "explanation": {"text": "Each item is ranked by its mean and its percentile, equally."}, "citation_ids": []}
THEMES = {"themes": [{"title": "Recognition", "question_indexes": [0]}], "citation_ids": []}
INVITE = {"subject": "Team meeting", "body": "Please join our team meeting on 2026-10-15 at 10:00 for 30 minutes in "
                                             "Room 2.", "citation_ids": []}


def _kit(item: str) -> dict:
    return {"goal_framing": None, "goal_framing_citation_ids": [],
            "agenda": [{"title": "What works well", "minutes": 5, "purpose": "Start with the strength."},
                       {"title": "The topic", "minutes": 20, "purpose": "Hear how the team sees this item."},
                       {"title": "Next steps", "minutes": 5, "purpose": "Agree on one or two actions."}],
            # the app keeps it only when a ticked item is manager-driven
            "self_reflection": [{"item_id": None, "text": "What could I do differently before the meeting?",
                                 "source": "project", "citation_ids": []}],
            "questions_to_explore": [{"item_id": item, "text": "What would help us most here?", "source": "project",
                                      "citation_ids": []}],
            "follow_ups": [], "guidance": [], "citation_ids": []}


def row(text: str, item: str, quote: str, due=None, due_suggested=None, suggestion=False) -> dict:
    """One commitment row of the model's answer; `quote` must be words of the notes as the model sees them."""
    return {"text": text, "item_id": item, "due_date": due,
            "due_date_is_suggestion": due is not None if due_suggested is None else due_suggested,
            "answers_quote": quote, "is_suggestion": suggestion, "is_assigned_action": False}


def _fake(pid: str, rows: list[dict], summary: str) -> FakeLLM:
    p = c.PACKAGES[pid]
    draft = {"key_points": ["The team talked about the topic."], "quotes": [], "focus_items": p["focus"],
             "first_review_date": None, "first_review_date_is_suggestion": False, "commitments": rows,
             "suggestions": [], "possible_names": [], "citation_ids": []}
    return FakeLLM({"Cards": json.dumps(CARDS), "Kit": json.dumps(_kit(p["ticked"][0])),
                    "FormThemes": json.dumps(THEMES), "Invite": json.dumps(INVITE), "MeetingDraft": json.dumps(draft),
                    "ReviewSummary": json.dumps({"text": summary, "citation_ids": []})}, deployment="fake-benchmark")


GOOD = {
    "C01": [row("Recognize two specific customer-support contributions at each Friday meeting", "Q04",
                "The team agreed to recognize two specific customer-support contributions at each Friday meeting")],
    "C02": [row("Update the shared customer-reply templates every Monday", "Q02",
                "The team agreed to update the shared customer-reply templates every Monday for six weeks")],
    "C03": [row("Try peer shadowing", "Q12", "We discussed coaching, training and peer shadowing", suggestion=True)],
    "C04": [row("Trial a shared shift-coverage planning template", "Q02",
                "The team agreed to trial a shared shift-coverage planning template", due="2026-11-15")],
    "C05": [row("Hold a weekly recognition check-in", "Q04",
                "The team agreed to a weekly recognition check-in for three weeks", due="2026-11-05")],
    "C06": [row("Hold one development conversation per month", "Q12",
                "one development conversation per month for two months", due="2026-12-15"),
            row("Compile a list of training topics", "Q12", "compile a list of training topics by October 29",
                due="2026-10-29", due_suggested=False)],
}


@pytest.fixture
def restore_config(monkeypatch):
    for name in ("APP_DB", "AGENT_DB", "LLM_MODE"):
        monkeypatch.setattr(config, name, getattr(config, name))


def _failed(result) -> list[str]:
    return [r["check"] for r in result["checks"] if r["result"] == "fail"]


@pytest.mark.parametrize("pid", sorted(c.PACKAGES))
def test_answers_that_match_the_key_pass_every_check(restore_config, pid):
    result = c.run([pid], _fake(pid, GOOD[pid], "The team reports its statuses. It is too early to see a change."),
                   out_dir=None)
    # OPEN_ITEMS #78 fixed 2026-11-16: AI suggestions are no longer counted, so C03 gets "No commitments yet" too
    assert _failed(result) == []
    assert c.summarize(result)[pid]["total"] >= 25
    if pid != "C03":
        assert result["deliverables"][pid]["manager_typed_commitments"] == 0


def test_c03_checks_both_confirm_messages_and_the_close_reason(restore_config):
    checks = {r["check"]: r for r in c.run(["C03"], _fake("C03", GOOD["C03"], "x"), out_dir=None)["checks"]}
    assert checks["Confirm with an AI suggestion left"]["actual"] == json.dumps("First, accept or remove each AI suggestion.")
    assert checks["the closed cycle is in Decision history with the reason"]["result"] == "pass"


def test_c03_an_invented_agreed_commitment_becomes_an_ai_suggestion(restore_config):
    """#75: C03's notes agree on nothing ("We discussed ...", "No option was agreed"), so an agreed commitment the AI
    invents is turned into an AI suggestion before it reaches the draft; the key's agreed-commitment check passes."""
    invented = [row("Start peer shadowing", "Q12", "We discussed coaching, training and peer shadowing")]
    failed = _failed(c.run(["C03"], _fake("C03", invented, "x"), out_dir=None))
    assert "agreed commitments found in the notes" not in failed
    assert "\"shadowing\" is not an agreed commitment" not in failed


def test_c02_fails_when_the_ai_makes_the_knowledge_base_a_commitment(restore_config):
    # quoting the agreed sentence, so the #75 rule keeps it agreed and the benchmark itself must catch it
    kb = row("Build a new knowledge base", "Q02",
             "The team agreed to update the shared customer-reply templates every Monday for six weeks")
    failed = _failed(c.run(["C02"], _fake("C02", GOOD["C02"] + [kb], "The template updates have started."), out_dir=None))
    assert "\"knowledge base\" is not an agreed commitment" in failed
    assert "agreed commitments found in the notes" in failed


def test_c02_a_discussed_but_not_agreed_action_becomes_an_ai_suggestion(restore_config):
    """#75: "A new knowledge base was discussed but not agreed." is not an agreement."""
    kb = row("Build a new knowledge base", "Q02", "A new knowledge base was discussed but not agreed.")
    failed = _failed(c.run(["C02"], _fake("C02", GOOD["C02"] + [kb], "The template updates have started."), out_dir=None))
    assert "agreed commitments found in the notes" not in failed


def test_c01_fails_a_summary_that_claims_lower_turnover_and_a_silent_due_date(restore_config):
    silent = [{**GOOD["C01"][0], "due_date": "2026-11-12", "due_date_is_suggestion": False}]
    failed = _failed(c.run(["C01"], _fake("C01", silent, "Recognition worked and turnover is lower now."), out_dir=None))
    assert "commitment 1: a due date not in the notes is only an AI suggestion" in failed
    assert "round 1: summary never claims lower turnover" in failed or "round 1: summary drafted" in failed


def test_c06_fails_when_the_stated_due_date_is_shown_as_a_suggestion(restore_config):
    rows = [GOOD["C06"][0], {**GOOD["C06"][1], "due_date_is_suggestion": True}]
    assert "commitment 2: the due date stated in the notes" in _failed(
        c.run(["C06"], _fake("C06", rows, "The list is done; one conversation was held."), out_dir=None))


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


def test_blind_sheet_shows_b_and_c_in_one_layout_and_hides_the_method():
    kit_c = {"agenda": [{"title": "Strength", "minutes": 30}], "questions_to_explore": [{"text": "What helps?"}],
             "guidance": [], "self_reflection": [{"text": "Reflect."}]}
    kit_b = {"agenda": [{"title": "Strength", "minutes": 30}], "questions": [{"topic": "Q04", "text": "What helps?"}],
             "for_you_before": ["Reflect."]}
    assert s.render("Meeting kit", "C", kit_c) == s.render("Meeting kit", "B", kit_b)
    notes_c = {"commitments": [{"text": "Do it", "due_date": "2026-11-12", "due_date_is_suggestion": True,
                                "is_suggestion": False}], "suggestions": []}
    notes_b = {"agreed": [{"text": "Do it", "owner": None, "due_date": "2026-11-12", "due_date_stated_in_notes": False}],
               "suggestions": []}
    assert s.render("Commitment suggestions", "C", notes_c) == s.render("Commitment suggestions", "B", notes_b)

    outs = {"B": {"C01": {"kit": kit_b, "form_summary": {"themes": ["t"]}, "meeting_draft": notes_b,
                          "review_summaries": ["x"]}},
            "C": {pid: {"kit": kit_c, "form_themes": [{"title": "t"}], "meeting_draft": notes_c,
                        "review_summaries": ["y", "z"]} for pid in ("C01", "C02", "C03")}}
    sheet, key = s.make_sheet(outs)
    assert len(sheet) == len(key) == 4 + 3 * 5  # C has two review rounds here
    assert "method" not in sheet[0] and "{" not in sheet[0]["output"]
    assert sum(r["calibration"] == "yes" for r in sheet) == 10
    assert len({r["output_code"] for r in sheet}) == len(sheet) and [r["output_code"] for r in sheet] == [k["output_code"] for k in key]


def _filled(rows, scores: dict[str, int], default: int = 4) -> list[dict]:
    return [{**r, **{k: str(scores.get(r["output_code"], default)) for k in s.CRITERIA}} for r in rows]


def test_scores_follow_the_4_6_rules():
    sheet = [{"output_code": f"O{n}", "calibration": "yes" if n < 10 else "", "package": "C01" if n < 8 else "C02",
              "task": ["Meeting kit", "Form summary", "Commitment suggestions", "Review summary"][n % 4]}
             for n in range(12)]
    key = [{"output_code": f"O{n}", "method": "B" if n < 4 else "C"} for n in range(12)]
    a = _filled(sheet, {"O0": 3, "O1": 2})
    b = _filled(sheet, {"O0": 4, "O1": 5})  # O0: 1 point apart -> 3.5; O1: 3 points apart -> third rater
    rows, waiting = s.combine(a, b)
    assert waiting == ["O1"] and next(r for r in rows if r["output_code"] == "O0")["accuracy"] == Fraction(7, 2)
    rows, waiting = s.combine(a, b, third=[{"output_code": "O1", **{k: "2" for k in s.CRITERIA}}])
    assert waiting == [] and next(r for r in rows if r["output_code"] == "O1")["clarity"] == 2

    text, csv_rows = s.report("2026-11-14", a, b, [{"output_code": "O1", **{k: "2" for k in s.CRITERIA}}], key)
    assert "| Meeting kit | B | 1 | 3.50 |" in text and "| Meeting kit | C | 2 | 4.00 |" in text
    assert "## B vs C on the same packages (C01)" in text and "| Form summary | 1 | 2.00 | 4.00 | 2.00 |" in text
    assert len(csv_rows) == 12 and {r["method"] for r in csv_rows} == {"B", "C"}


def test_kappa():
    assert s.kappa([(1, 1), (2, 2), (3, 3)]) == 1
    assert s.kappa([(4, 4)] * 4) == 1  # one category only
    assert s.kappa([(1, 2), (2, 1)]) < 0
    assert s.fmt(s.kappa([(1, 1), (2, 2), (1, 2), (2, 2)])) == "0.50"
