"""Code-only statistics (SPEC 4.1-4.8). Decimal/Fraction only; floats are never used.

ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Iterable, Sequence

import config

TWO_DP = Decimal("0.01")
MINUS = "−"


# ---------------------------------------------------------------- types
@dataclass(frozen=True)
class ItemStat:
    item_id: str
    mean: Decimal | None
    prev_mean: Decimal | None
    percentile: int | None
    n: int


# ---------------------------------------------------------------- conversions
def to_decimal(value: Fraction | Decimal | None) -> Decimal | None:
    """Exact-enough Decimal (28 significant digits) of a Fraction; used for storage and lookup."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    return Decimal(value.numerator) / Decimal(value.denominator)


def round2(value: Decimal | Fraction) -> Decimal:
    return to_decimal(value).quantize(TWO_DP, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------- 4.1 - 4.4
def item_mean(c1: int, c2: int, c3: int, c4: int, c5: int) -> Fraction | None:
    n = c1 + c2 + c3 + c4 + c5
    if n == 0:
        return None
    return Fraction(1 * c1 + 2 * c2 + 3 * c3 + 4 * c4 + 5 * c5, n)


def change(mean, prev_mean):
    """Unrounded change; None if either side is None (caller passes None for a sub-MIN_N previous)."""
    if mean is None or prev_mean is None:
        return None
    return mean - prev_mean


def mean_of(values: Iterable) -> Fraction | Decimal | None:
    values = list(values)
    if not values or any(v is None for v in values):
        return None
    return sum(values, start=type(values[0])(0)) / len(values)


def overall_mean(item_means: dict[str, object]) -> object | None:
    """Unrounded mean of the 12 item means Q01-Q12 (Q00 excluded)."""
    return mean_of(item_means.get(i) for i in config.Q12_IDS)


def is_decline(change_value) -> bool:
    """Decline Indicator: DISPLAYED change <= threshold. Never for Q00 (caller's job)."""
    if change_value is None:
        return False
    return round2(change_value) <= config.DECLINE_THRESHOLD


# ---------------------------------------------------------------- percentiles (4.5, 4.6)
def percentile_band(percentile: int) -> str:
    for floor, label in config.PERCENTILE_BANDS:
        if percentile >= floor:
            return label
    return config.PERCENTILE_BANDS[-1][1]


def empirical_percentiles(means: Sequence[Decimal]) -> dict[Decimal, int]:
    """DEMO PROFILE Synthetic Benchmark: share of team means at or below each mean, x100."""
    n = len(means)
    out: dict[Decimal, int] = {}
    for m in set(means):
        share = Decimal(sum(1 for x in means if x <= m) * 100) / Decimal(n)
        out[m] = max(1, min(99, int(share.quantize(Decimal(1), rounding=ROUND_HALF_UP))))
    return out


# ---------------------------------------------------------------- formats (2.5)
def fmt_mean(value) -> str:
    return "Insufficient data" if value is None else str(round2(value))


def fmt_change(value) -> str:
    if value is None:
        return "—"
    r = round2(value)
    if r == 0:
        return "0.00"
    return f"+{r}" if r > 0 else f"{MINUS}{abs(r)}"


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def fmt_percentile(percentile: int | None) -> str:
    if percentile is None:
        return "Insufficient data"
    return f"{ordinal(percentile)} ({percentile_band(percentile)})"


def fmt_rank(value: Decimal | float | int) -> str:
    """Rank text format: exact value, trailing zeros removed ("3", "2.5", "5.25")."""
    d = Decimal(str(value))
    text = format(d.normalize(), "f")
    return text


def fmt_kpi(metric_id: str, value: Decimal | None) -> str:
    if value is None:
        return "—"
    display = config.KPIS[metric_id][2]
    if display == "pct1":
        return f"{(value * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"
    step = Decimal("0.01") if display == "dec2" else Decimal("0.1")  # SPEC 2.2: rates such as safety incidents, 2 dp
    return str(value.quantize(step, rounding=ROUND_HALF_UP))


def kpi_change(metric_id: str, value: Decimal, prev: Decimal) -> dict:
    """Change since the previous period, in display units ("pts" for rates), and whether it is better.
    Business results have no decline threshold (SPEC), so the verdict is only better / worse / same."""
    _, better, display = config.KPIS[metric_id]
    delta = (value - prev) * (100 if display == "pct1" else 1)
    step = Decimal("0.01") if display == "dec2" else Decimal("0.1")
    r = delta.quantize(step, rounding=ROUND_HALF_UP)
    unit = " pts" if display == "pct1" else ""
    text = f"{Decimal(0).quantize(step)}{unit}" if r == 0 else f"+{r}{unit}" if r > 0 else f"−{abs(r)}{unit}"
    verdict = "same" if r == 0 else "better" if (r < 0) == (better == "lower") else "worse"
    return {"change": text, "verdict": verdict}
