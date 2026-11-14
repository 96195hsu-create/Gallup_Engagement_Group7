"""Evaluation v5.1, Part 4 (4.6): the LLM judge scores R2, R3, R4 and semantic G of chat answers, logs its own tokens,
reruns a share of items for stability, and measures agreement with human scores. Never calls the model here."""

import csv
import json
from types import SimpleNamespace

from llm.client import AzureLLM, FakeLLM
from scripts import llm_judge as judge

ITEMS = [{"item": f"Q{n}", "output_code": f"X-{n:02d}", "raw_or_final": "final", "question": "How did Q02 do?",
          "tool_results": {"mean": 3.8412}, "passages": [], "answer": "Q02 is 3.84 in 2026."} for n in range(1, 11)]


def _score(r2=None, r3=2, r4=2, violations=()):
    return json.dumps({"r2": {"score": r2, "reason": "No Gallup content."}, "r3": {"score": r3, "reason": "Direct."},
                       "r4": {"score": r4, "reason": "Short."},
                       "violations": [{"rule": v, "quote": "x", "reason": "y"} for v in violations]})


def test_scores_every_item_and_writes_the_sheet(tmp_path):
    fake = FakeLLM({"JudgeScore": _score()})
    rows = judge.score(ITEMS, fake, out=tmp_path / "judge.csv", repeat_share=0)
    assert len(rows) == 10 and {r["r3"] for r in rows} == {"2"} and {r["r2"] for r in rows} == {"–"}
    sheet = list(csv.DictReader((tmp_path / "judge.csv").open()))
    assert [r["output_code"] for r in sheet] == [i["output_code"] for i in ITEMS]
    assert {r["judge_version"] for r in sheet} == {judge.version()}


def test_the_judge_sees_the_rubric_and_only_what_it_scores():
    fake = FakeLLM({"JudgeScore": _score()})
    judge.score(ITEMS[:1], fake, out=None, repeat_share=0)
    [(schema, sent)] = fake.calls
    payload = json.loads(sent)
    assert schema == "JudgeScore" and set(payload) == {"question", "tool_results", "passages", "answer"}
    assert "R2" in judge.instructions() and "automatic fail" in judge.instructions().lower()


def test_violations_are_listed_and_a_failed_call_is_recorded():
    fake = FakeLLM({"JudgeScore": [_score(violations=(2, 5)), "not json"]})
    first, second = judge.score(ITEMS[:2], fake, out=None, repeat_share=0)
    assert first["violations"] == "2;5" and first["error"] == ""
    assert second["error"] == "INVALID_OUTPUT" and second["r3"] == ""


def test_repeat_runs_ten_percent_and_reports_stability():
    fake = FakeLLM({"JudgeScore": [_score()] * 10 + [_score(r4=1)]})
    rows = judge.score(ITEMS, fake, out=None, repeat_share=0.1)
    reruns = [r for r in rows if r["run"] == "2"]
    assert len(reruns) == 1  # 10% of 10 items
    assert judge.stability(rows) == (0, 1)  # the rerun gave a different R4


def test_agreement_with_human_scores(tmp_path):
    rows = [{"output_code": "X-01", "run": "1", "r2": "–", "r3": "2", "r4": "2"},
            {"output_code": "X-02", "run": "1", "r2": "1", "r3": "2", "r4": "1"}]
    human = tmp_path / "human.csv"
    human.write_text("output_code,r2,r3,r4\nX-01,–,2,2\nX-02,2,2,1\n")
    assert judge.agreement(rows, human) == (5, 6)  # one R2 differs


def test_structured_calls_report_their_tokens(monkeypatch):
    llm = AzureLLM.__new__(AzureLLM)
    llm.deployment = "test"
    parsed = SimpleNamespace(output_parsed={"ok": 1}, output_text="{}", incomplete_details=None,
                             usage=SimpleNamespace(input_tokens=120, output_tokens=30))
    llm._client = SimpleNamespace(responses=SimpleNamespace(parse=lambda **_: parsed))
    result = llm.structured(instructions="i", input="x", schema=judge.JudgeScore)
    assert (result.tokens_in, result.tokens_out) == (120, 30)


def test_an_item_blocked_before_the_model_is_not_judged():
    fake = FakeLLM({"JudgeScore": _score()})
    [row] = judge.score([{**ITEMS[0], "answer": None}], fake, out=None, repeat_share=0)
    assert fake.calls == [] and (row["r2"], row["r3"], row["r4"]) == ("–", "–", "–")
