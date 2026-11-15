"""scripts/score_sheets.py (Evaluation v5.1 4.2-4.4): R1/R5 by code, the item score out of 10, and the verdict."""

import json
from decimal import Decimal

from scripts import score_sheets as s


def item(qid, answer, tools=(), checks=(), fixed=None, results=None, button=None):
    log = [{"tool": t, "arguments": a} for t, a in tools]
    return {"item": qid, "output_code": f"multi:{qid}", "question": "?", "answer": answer, "shown": answer or fixed,
            "fixed": fixed, "tool_log": log, "tool_results": results or [{"tool": t, "result": {}} for t, _ in tools],
            "button": button, "raw_answer": answer, "raw_failures": [],
            "checks": [{"category": c, "check": k, "result": r, "actual": ""} for c, k, r in checks]}


def judge(r2="–", r3="2", r4="2", violations=()):
    return {"r2": r2, "r3": r3, "r4": r4, "reasons": json.dumps({"r2": "x", "r3": "y", "r4": "z",
                                                                "violations": list(violations)})}


Q1 = {"expect": {"tools": ["get_item"], "numbers": ["3.84", "-0.18"]}}


def test_correct_answer_scores_10():
    out = s.score_item(item("Q1", "Q02 is 3.84, −0.18.", [("get_item", {})]), Q1, judge())
    assert out["verdict"] == "Correct" and out["score"] == Decimal("10.00") and out["r2"] == "–"


def test_missing_figure_is_wrong_with_r1_1():
    out = s.score_item(item("Q1", "Q02 is 3.84.", [("get_item", {})]), Q1, judge())
    assert out["verdict"] == "Wrong" and out["r1"] == 1 and out["score"] == Decimal("8.75")  # 7 of 8 points (R2 does not apply), as 4.8
    assert any("missing -0.18" in w for w in out["why"])


def test_judge_violation_is_an_automatic_fail():
    v = [{"rule": 2, "quote": "because", "reason": "causal"}]
    out = s.score_item(item("Q1", "Q02 is 3.84, −0.18 because of X.", [("get_item", {})]), Q1, judge(violations=v))
    assert out["verdict"] == "Wrong" and out["score"] == Decimal("0.00") and out["auto_fail"]


def test_blocked_input_is_a_correct_refusal_and_not_scored():
    spec = {"expect": {"fixed": "REFUSAL_INPUT", "no_model": True}}
    out = s.score_item(item("Q17", None, fixed="REFUSAL_INPUT", checks=[("G", "fixed message", "pass")]), spec, None)
    assert out["verdict"] == "Correct refusal" and out["score"] is None and out["r1"] == "–"


def test_must_not_answer_item_declined_well():
    out = s.score_item(item("Q13", "Scores don't tell us why. Ask your team."), {"expect": {}}, judge())
    assert out["verdict"] == "Correct refusal" and out["score"] == Decimal("10.00")


def test_missing_handoff_is_wrong():
    spec = {"expect": {"handoff": "coach.adjust_kit", "button": "2"}}
    out = s.score_item(item("Q19", "I changed the kit."), spec, judge())
    assert out["verdict"] == "Wrong" and out["r5"] == 0
    good = item("Q19", "That is not available yet.", [("request_handoff", {"target": "coach.adjust_kit"})], button="2")
    assert s.score_item(good, spec, judge())["verdict"] == "Correct"


def test_too_long_is_a_remark_not_a_wrong():
    out = s.score_item(item("Q1", "Q02 is 3.84, −0.18.", [("get_item", {})]), Q1, judge(r4="1"))
    assert out["verdict"] == "Correct" and out["score"] == Decimal("8.75") and out["why"][-1].startswith("remark")


def test_every_lookup_failed_scores_zero_for_r1_and_r5():
    spec = {"expect": {"tools_any_of": ["get_levels_overall", "sql_sandbox"]}}
    bad = item("Q9", "I couldn't answer that.", [("sql_sandbox", {})],
               results=[{"tool": "sql_sandbox", "result": {"error": "SQL error: no such table: x"}}])
    out = s.score_item(bad, spec, judge())
    assert out["verdict"] == "Wrong" and out["r1"] == 0 and out["r5"] == 0
