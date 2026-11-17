"""Evaluation v5.1, 3.2: the switch that loads the single-prompt baseline (baseline-1) for every mode."""

import pytest

import config
from llm.prompt_loader import load_prompt

MODES = [("results_analysis", "card_rationales"), ("coach", "generate_kit"), ("coach", "form_themes"),
         ("plan_followup", "extract_notes"), ("plan_followup", "invite_message"),
         ("plan_followup", "review_summary"), ("orchestrator", "chat")]


def _body(agent, mode):
    return (config.PROMPTS_DIR / agent / f"{mode}.md").read_text().partition("\n")[2]


def test_default_loads_one_agent_mode(monkeypatch):
    monkeypatch.setattr(config, "PROMPT_SET", "multi")
    version, text = load_prompt("coach", "generate_kit")
    assert version == "12" and "# coach/generate_kit" in text and "# plan_followup/extract_notes" not in text


def test_baseline_1_is_one_prompt_with_every_mode_unchanged(monkeypatch):
    monkeypatch.setattr(config, "PROMPT_SET", "baseline-1")
    loaded = {m: load_prompt(*m) for m in MODES}
    assert {v for v, _ in loaded.values()} == {"baseline-1"}  # agent_calls.prompt_version marks method C-single
    texts = {t for _, t in loaded.values()}
    assert len(texts) == 1  # the same prompt for every mode
    text = texts.pop()
    shared = (config.PROMPTS_DIR / "shared_rules.md").read_text().replace("{{CANARY}}", config.CANARY)
    assert text.startswith(shared) and text.count(shared) == 1
    for agent, mode in MODES:  # merged without rewriting
        assert _body(agent, mode).replace("{{CANARY}}", config.CANARY).strip() in text
    assert "{{CANARY}}" not in text


def test_unknown_prompt_set_is_refused(monkeypatch):
    monkeypatch.setattr(config, "PROMPT_SET", "baseline-2")
    with pytest.raises(ValueError):
        load_prompt("coach", "generate_kit")
