"""Level scores (SPEC 4.8). No level percentile; each level shows its lowest-percentile item."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel

import config
from tools.stats import ItemStat, change, mean_of


class LevelScore(BaseModel):
    level: str
    name: str
    question: str
    items: list[str]
    mean: Decimal | None
    prev_mean: Decimal | None
    change: Decimal | None
    lowest_percentile_item: str | None


def level_scores(stats: dict[str, ItemStat]) -> list[LevelScore]:
    out = []
    for key, (name, question, items) in config.LEVELS.items():
        rows = [stats.get(i) for i in items]
        mean = mean_of(r.mean if r else None for r in rows)
        prev = mean_of(r.prev_mean if r else None for r in rows)
        with_pct = [r for r in rows if r and r.percentile is not None and r.mean is not None]
        lowest = min(with_pct, key=lambda r: (r.percentile, r.mean, r.item_id)).item_id if with_pct else None
        out.append(LevelScore(level=key, name=name, question=question, items=list(items), mean=mean,
                              prev_mean=prev, change=change(mean, prev), lowest_percentile_item=lowest))
    return out
