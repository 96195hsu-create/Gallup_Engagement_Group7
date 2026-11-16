"""Task 03 A3: the text catalog is SPEC v1.7 6.4 word for word, and the removed v1.5 keys are gone."""

import re
from pathlib import Path

from core.messages import MESSAGES

SPEC = Path(__file__).resolve().parents[2] / "spec" / "SPEC" / "06_messages.md"


def _spec_catalog() -> dict[str, str]:
    rows = re.findall(r"^\| ([A-Z][A-Za-z0-9_]+) \| (?:[^|]* \| )?([^|\n]+) \|$", SPEC.read_text(), flags=re.M)
    out: dict[str, str] = {}
    for key, text in rows:
        out.setdefault(key, text.strip())
    return out


def _demo1_catalog() -> dict[str, str]:
    """SPEC 15 messages written as `KEY` = "text" (steps 3 and 4 were built early: spec/OPEN_ITEMS.md #60)."""
    text = (SPEC.parent / "15_demo1.md").read_text()
    return dict(re.findall(r'`([A-Z][A-Z0-9_]+)` = "([^"]+)"', text))


def test_catalog_matches_spec_word_for_word():
    spec = _spec_catalog()
    assert {k: MESSAGES[k] for k in spec} == spec
    demo1 = {k: v for k, v in _demo1_catalog().items() if k in MESSAGES}
    assert demo1 == {"FORM_HIDDEN": "Answers show once {n} or more people have responded. Answers are anonymous.",
                     # SPEC 15.1 several cycles
                     "ITEM_IN_ACTIVE_CYCLE": "{item} is already a focus item of {cycle_name}. Add actions there, or close that cycle first.",
                     "CYCLE_LIMIT": "This team already has {n} active cycles. Close one before starting another."}
    assert {k: MESSAGES[k] for k in demo1} == demo1
    assert set(MESSAGES) - set(spec) - set(demo1) == {"NOT_BUILT"}  # skeleton text, listed in spec/OPEN_ITEMS.md


def test_removed_keys_are_gone():
    gone = {"WHY_REDIRECT", "OUT_OF_SCOPE", "CLARIFY_ITEM", "CLARIFY_GENERIC", "NOT_IN_DOCS", "SCREEN_REQUEST_UNSUPPORTED",
            "CONFIRM_SAVE_DEFAULT", "CONFIRM_RESET_DEFAULT", "NEXT_QUARTERLY_UPDATE", "DONE"}
    assert not gone & set(MESSAGES)
