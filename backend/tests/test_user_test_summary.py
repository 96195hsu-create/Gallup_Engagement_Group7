"""scripts/user_test_summary.py (Evaluation v5.1 3.7): the SUS score and the session summary."""

from decimal import Decimal

import pytest

from scripts import user_test_summary as u


def test_sus_scoring():
    assert u.sus([5, 1] * 5) == Decimal("100")
    assert u.sus([1, 5] * 5) == Decimal("0")
    assert u.sus([3] * 10) == Decimal("50")
    with pytest.raises(ValueError):
        u.sus([3] * 9)


def test_summary_of_one_participant():
    obs = [{"participant": "P1", "task": t, "start": s, "end": e, "completed": "yes", "ai_kept": k, "ai_edited": "0",
            "ai_removed": r, "read_aloud": a} for t, s, e, k, r, a in
           (("T3", "14:00", "14:06", "3", "1", "1"), ("T5", "14:10", "14:15", "2", "0", "0"))]
    q = [{"form": "post", "kit_rating": "4", "trust": "3", "would_use": "yes",
          **{f"s{i}": "4" if i % 2 else "2" for i in range(1, 11)}}]
    s = u.summary(obs, q)
    assert s["M-02 median minutes"] == "10.00" and s["SUS mean"] == "75.00" and s["M-04 kit rating mean"] == "4.00"
    assert s["AI suggestions kept unchanged"] == "5/6" and s["read aloud per participant"] == {"P1": 1}
    assert s["targets"] == {"M-04 >= 4.0": True, "SUS >= 68": True}
