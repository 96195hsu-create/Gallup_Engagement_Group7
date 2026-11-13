"""SPEC 13.3 #28 and Evaluation v5.1 category I: scripts/demo_walkthrough.py drives a team through steps 1, 2, 5, 6, 7
and Finish this cycle, with a FakeLLM and with no model, and checks that a hidden team stays hidden."""

import json

import pytest

import config
from llm.client import FakeLLM
from scripts import demo_walkthrough as walk

pytestmark = pytest.mark.skipif(not (config.DATASET_DIR / "data").exists(), reason="needs data/raw/ (git-ignored)")


@pytest.fixture
def restore_config(monkeypatch):
    """The script points config at its own temporary database; monkeypatch puts everything back afterwards."""
    for name in ("APP_DB", "AGENT_DB", "LLM_MODE", "api_key"):
        monkeypatch.setattr(config, name, getattr(config, name))


def test_demo_team_and_a_hidden_team_pass_in_both_modes(restore_config):
    rows = walk.run(("fake", "fallback"), ["T006", "T020"])
    assert [(r["mode"], r["team_id"], r["expected"], r["result"]) for r in rows] == [
        ("fake", "T006", "complete", "pass"), ("fake", "T020", "hidden", "pass"),
        ("fallback", "T006", "complete", "pass"), ("fallback", "T020", "hidden", "pass")]
    fake_t006 = rows[0]["ai_modes"].split()
    assert fake_t006 == ["card_rationales=ai", "extract_notes=ai", "generate_kit=ai", "review_summary=ai"]


def test_a_model_answer_that_fails_the_checks_is_reported(restore_config, monkeypatch):
    """The walkthrough must not pass when the AI path silently falls back."""
    good = walk._fake_for

    def bad_cards(*picks):
        fake = good(*picks)
        cards = json.loads(fake.responses["Cards"])
        cards["cards"][0]["why"] = "More recognition led to this score."  # a causal claim (SPEC 9.2 rule 7): the guard rejects it
        fake.responses["Cards"] = json.dumps(cards)
        return fake

    monkeypatch.setattr(walk, "_fake_for", bad_cards)
    [row] = walk.run(("fake",), ["T006"])
    assert row["result"] == "fail" and "card_rationales" in row["failed_check"]
