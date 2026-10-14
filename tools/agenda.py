"""Agenda minutes fix-up (SPEC 7.3), applied by code after the output guard."""

from __future__ import annotations

from fractions import Fraction


def scale_minutes(minutes: list[int], total: int) -> list[int]:
    """If the sum differs from total: scale by total/sum, floor, at least 1 each, then give the
    remaining minutes one at a time to the largest fractional parts (ties: earlier item)."""
    current = sum(minutes)
    if current == total or current == 0:
        return list(minutes)
    exact = [Fraction(m * total, current) for m in minutes]
    out = [max(1, int(x)) for x in exact]
    remaining = total - sum(out)
    order = sorted(range(len(exact)), key=lambda i: (-(exact[i] - int(exact[i])), i))
    for i in order[:max(0, remaining)]:
        out[i] += 1
    return out
