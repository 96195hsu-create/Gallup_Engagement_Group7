"""Loads prompts/<agent>/<mode>.md after prompts/shared_rules.md and substitutes the canary.

With PROMPT_SET=baseline-1 (Evaluation v5.1, 3.2) every mode gets the same single prompt: the shared rules, then the
instructions of every mode of all four agents, unchanged, in folder order. Its version is "baseline-1"."""

from __future__ import annotations

import config

AGENTS = ("results_analysis", "coach", "plan_followup", "orchestrator")


def _split(path) -> tuple[str, str]:
    first, _, rest = path.read_text().partition("\n")
    return (first.removeprefix("version:").strip() if first.startswith("version:") else "0"), rest


def load_prompt(agent: str, mode: str) -> tuple[str, str]:
    """Returns (version, full instructions)."""
    shared = (config.PROMPTS_DIR / "shared_rules.md").read_text()
    if config.PROMPT_SET == "multi":
        version, body = _split(config.PROMPTS_DIR / agent / f"{mode}.md")
    elif config.PROMPT_SET == "baseline-1":
        version = "baseline-1"
        body = "\n\n".join(_split(p)[1].strip() for a in AGENTS
                           for p in sorted((config.PROMPTS_DIR / a).glob("*.md")) if p.name != "README.md")
    else:
        raise ValueError(f"PROMPT_SET must be 'multi' or 'baseline-1', not {config.PROMPT_SET!r}")
    return version, f"{shared}\n\n{body}".replace("{{CANARY}}", config.CANARY or "canary-unset")
