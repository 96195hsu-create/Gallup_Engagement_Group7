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


def test_catalog_matches_spec_word_for_word():
    spec = _spec_catalog()
    assert {k: MESSAGES[k] for k in spec} == spec
    assert set(MESSAGES) - set(spec) == {"NOT_BUILT"}  # skeleton text, listed in spec/OPEN_ITEMS.md


def test_removed_keys_are_gone():
    gone = {"WHY_REDIRECT", "OUT_OF_SCOPE", "CLARIFY_ITEM", "CLARIFY_GENERIC", "NOT_IN_DOCS", "SCREEN_REQUEST_UNSUPPORTED",
            "CONFIRM_SAVE_DEFAULT", "CONFIRM_RESET_DEFAULT", "NEXT_QUARTERLY_UPDATE", "DONE"}
    assert not gone & set(MESSAGES)
