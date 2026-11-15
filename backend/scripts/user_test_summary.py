"""User test results (Evaluation v5.1, 3.7 and 3.4): M-02, M-04, SUS, trust, over-reliance and task completion from
evals/results/observations.csv and evals/results/questionnaires.csv (see evals/user_test_kit.md).

    uv run python scripts/user_test_summary.py
"""

from __future__ import annotations

import csv
import statistics
import sys
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "evals" / "results"


def sus(answers: list[int]) -> Decimal:
    """SUS score 0-100: odd items (1, 3, ...) score - 1, even items 5 - score, sum x 2.5."""
    if len(answers) != 10 or any(not 1 <= a <= 5 for a in answers):
        raise ValueError("SUS needs 10 answers from 1 to 5")
    return Decimal(sum(a - 1 if i % 2 == 0 else 5 - a for i, a in enumerate(answers))) * Decimal("2.5")


def _minutes(start: str, end: str) -> Decimal:
    t0, t1 = datetime.strptime(start, "%H:%M"), datetime.strptime(end, "%H:%M")
    return Decimal((t1 - t0).seconds) / 60


def _r(x) -> str:
    return str(Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP)) if x is not None else "–"


def summary(observations: list[dict], questionnaires: list[dict]) -> dict:
    by_p: dict[str, dict[str, dict]] = {}
    for o in observations:
        by_p.setdefault(o["participant"], {})[o["task"]] = o
    prep = [_minutes(t["T3"]["start"], t["T5"]["start"]) for t in by_p.values() if "T3" in t and "T5" in t]
    post = [q for q in questionnaires if q.get("form") == "post"]
    scores = [sus([int(q[f"s{i}"]) for i in range(1, 11)]) for q in post]
    kept = sum(int(o.get("ai_kept") or 0) for o in observations)
    shown = kept + sum(int(o.get("ai_edited") or 0) + int(o.get("ai_removed") or 0) for o in observations)
    tasks = sorted({o["task"] for o in observations})
    return {
        "participants": len(by_p),
        "M-02 median minutes": _r(statistics.median(prep)) if prep else "–",
        "M-04 kit rating mean": _r(statistics.mean(int(q["kit_rating"]) for q in post)) if post else "–",
        "SUS mean": _r(statistics.mean(scores)) if scores else "–",
        "trust mean": _r(statistics.mean(int(q["trust"]) for q in post)) if post else "–",
        "would use": f"{sum(q['would_use'] == 'yes' for q in post)}/{len(post)}",
        "AI suggestions kept unchanged": f"{kept}/{shown}",
        "read aloud per participant": {p: sum(int(o.get("read_aloud") or 0) for o in t.values()) for p, t in by_p.items()},
        "completion": {t: f"{sum(o['completed'] == 'yes' for o in observations if o['task'] == t)}/"
                          f"{sum(1 for o in observations if o['task'] == t)}" for t in tasks},
        "targets": {"M-04 >= 4.0": None if not post else statistics.mean(int(q["kit_rating"]) for q in post) >= 4,
                    "SUS >= 68": None if not scores else statistics.mean(scores) >= 68},
    }


def main() -> int:
    obs = list(csv.DictReader((RESULTS / "observations.csv").open()))
    qs = list(csv.DictReader((RESULTS / "questionnaires.csv").open()))
    if not obs:
        print("no sessions recorded yet in evals/results/observations.csv")
        return 0
    for k, v in summary(obs, qs).items():
        print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
