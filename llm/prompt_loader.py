"""Loads prompts/<agent>/<mode>.md after prompts/shared_rules.md and substitutes the canary."""

from __future__ import annotations

import config


def load_prompt(agent: str, mode: str) -> tuple[str, str]:
    """Returns (version, full instructions)."""
    shared = (config.PROMPTS_DIR / "shared_rules.md").read_text()
    body = (config.PROMPTS_DIR / agent / f"{mode}.md").read_text()
    first, _, rest = body.partition("\n")
    version = first.removeprefix("version:").strip() if first.startswith("version:") else "0"
    text = f"{shared}\n\n{rest}".replace("{{CANARY}}", config.CANARY or "canary-unset")
    return version, text
