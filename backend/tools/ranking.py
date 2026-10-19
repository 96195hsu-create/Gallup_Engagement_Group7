"""Q12 ranking rule (SPEC 4.10). The Business Goal and the Decline Indicator never enter here."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal, Sequence

from pydantic import BaseModel

import config
from tools.stats import ItemStat

RankMethod = Literal["average", "min", "dense"]


class RankRow(BaseModel):
    item_id: str
    mean: Decimal
    percentile: int
    r_mean: Decimal
    r_pct: Decimal
    combined: Decimal


class Pick(BaseModel):
    item_id: str
    decided_by: Literal["no_tie", "foundational", "item_number"]
    tied_with: list[str]


class RankingResult(BaseModel):
    survey_id: str
    rows: list[RankRow]
    excluded: list[str]
    strength: Pick | None
    opportunities: list[Pick]


def rank_desc(values: Sequence[Decimal], method: RankMethod = "average") -> list[Decimal]:
    """Rank with highest = 1. 'average' gives tied items the mean of their positions."""
    order = sorted(set(values), reverse=True)
    out: list[Decimal] = []
    for v in values:
        higher = sum(1 for x in values if x > v)
        ties = sum(1 for x in values if x == v)
        if method == "average":
            out.append(Decimal(higher) + Decimal(ties + 1) / 2)
        elif method == "min":
            out.append(Decimal(higher + 1))
        else:  # dense
            out.append(Decimal(order.index(v) + 1))
    return out


def _pick(candidates: list[RankRow], best: Literal["low", "high"]) -> Pick:
    target = min(c.combined for c in candidates) if best == "low" else max(c.combined for c in candidates)
    tied = [c.item_id for c in candidates if c.combined == target]
    if len(tied) == 1:
        return Pick(item_id=tied[0], decided_by="no_tie", tied_with=[])
    foundational = [i for i in tied if i in config.FOUNDATIONAL]
    if len(foundational) == 1:
        chosen, rule = foundational[0], "foundational"
    else:
        pool = foundational or tied
        chosen, rule = sorted(pool)[0], "item_number"
    return Pick(item_id=chosen, decided_by=rule, tied_with=[i for i in tied if i != chosen])


def rank_items(items: Sequence[ItemStat], survey_id: str, method: RankMethod = "average") -> RankingResult:
    q12 = [s for s in items if s.item_id in config.Q12_IDS]
    eligible = [s for s in q12 if s.mean is not None and s.percentile is not None]
    excluded = sorted(s.item_id for s in q12 if s not in eligible)
    excluded += sorted(set(config.Q12_IDS) - {s.item_id for s in q12})

    r_mean = rank_desc([s.mean for s in eligible], method)
    r_pct = rank_desc([Decimal(s.percentile) for s in eligible], method)
    rows = [
        RankRow(item_id=s.item_id, mean=s.mean, percentile=s.percentile,
                r_mean=rm, r_pct=rp, combined=(rm + rp) / 2)
        for s, rm, rp in zip(eligible, r_mean, r_pct)
    ]

    remaining = list(rows)
    strength = opportunities = None
    picks: list[Pick] = []
    if remaining:
        strength = _pick(remaining, "low")
        remaining = [r for r in remaining if r.item_id != strength.item_id]
    for _ in range(2):
        if remaining:
            p = _pick(remaining, "high")
            picks.append(p)
            remaining = [r for r in remaining if r.item_id != p.item_id]
    opportunities = picks
    return RankingResult(survey_id=survey_id, rows=rows, excluded=sorted(set(excluded)),
                         strength=strength, opportunities=opportunities)
