"""Review evidence (SPEC 4.12, 4.13), annual version (Demo Profile: KPI periods are annual).

Pure functions. The KpiEvidence status keeps SPEC's enum value "next_quarterly_update";
its display text is NEXT_QUARTERLY_UPDATE ("Next annual update" in the Demo Profile).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Callable, Literal, Sequence

from pydantic import BaseModel

import config


class KpiEvidence(BaseModel):
    metric_id: str
    before_period_id: str | None
    after_period_id: str | None
    status: Literal["available", "next_quarterly_update"]
    direction: Literal["better", "worse", "same"] | None


class Q12Evidence(BaseModel):
    item_id: str
    before_survey_id: str
    after_survey_id: str


def kpi_evidence(metric_id: str, baseline_period_id: str | None, set_on: date, held_date: date,
                 periods: Sequence[tuple[str, date]], values: dict[str, Decimal]) -> KpiEvidence:
    """`before` = the goal's baseline period. `after` = the latest period with
    measured_to > set_on and measured_to <= held_date (and a value). None -> next update."""
    candidates = [(end, pid) for pid, end in periods if set_on < end <= held_date and pid in values]
    if not candidates or baseline_period_id not in values:
        return KpiEvidence(metric_id=metric_id, before_period_id=baseline_period_id, after_period_id=None,
                           status="next_quarterly_update", direction=None)
    after = max(candidates)[1]
    before_v, after_v = values[baseline_period_id], values[after]
    better = config.KPIS[metric_id][1]
    if after_v == before_v:
        direction = "same"
    elif (after_v < before_v) == (better == "lower"):
        direction = "better"
    else:
        direction = "worse"
    return KpiEvidence(metric_id=metric_id, before_period_id=baseline_period_id, after_period_id=after,
                       status="available", direction=direction)


def q12_evidence(ranking_survey: tuple[str, date], chosen_items: Sequence[str], held_date: date,
                 surveys: Sequence[tuple[str, date]], passes_min_n: Callable[[str], bool]) -> list[Q12Evidence]:
    """One entry per chosen item when a newer survey (<= held_date) passes MIN_N; otherwise empty."""
    r_id, r_date = ranking_survey
    newer = sorted((d, s) for s, d in surveys if r_date < d <= held_date and passes_min_n(s))
    if not newer:
        return []
    after = newer[-1][1]
    return [Q12Evidence(item_id=i, before_survey_id=r_id, after_survey_id=after) for i in chosen_items]
