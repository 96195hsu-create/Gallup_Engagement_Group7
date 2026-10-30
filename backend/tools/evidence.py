"""Review evidence (SPEC 3.2 schemas, 4.12, 4.13). Pure functions; the caller reads the database.

- `kpi_evidence`: before = the goal's baseline year; after = the latest year with available_on > goal.set_on and
  <= held_date (and a value); none -> status "next_value" (shown as NEXT_VALUE "Next value: {year} survey").
  Direction follows the metric's `better` direction; "same" when the DISPLAYED change is 0 (SPEC 2.2), so the caller
  passes `change_is_zero(before, after)` built on the app's KPI change formatter.
- `q12_evidence`: one entry per focus item when a survey dated after the ranking survey and on or before held_date
  exists and passes MIN_N.
- `model_view`: what review_summary may receive (SPEC 7.4): KPI status and direction, Q12 evidence item ids. The
  display values of 4.13 are shown on step 7 and frozen in the review record; they never reach a model.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Callable, Literal, Sequence

from pydantic import BaseModel


class KpiEvidence(BaseModel):
    metric_id: str
    before_year: int
    after_year: int | None
    status: Literal["available", "next_value"]
    direction: Literal["better", "worse", "same"] | None


class Q12Evidence(BaseModel):
    item_id: str
    before_survey_id: str
    after_survey_id: str


def kpi_evidence(metric_id: str, better: Literal["higher", "lower"], baseline_year: int, set_on: date,
                 held_date: date, years: Sequence[tuple[int, date]], values: dict[int, Decimal],
                 change_is_zero: Callable[[Decimal, Decimal], bool] = lambda before, after: before == after
                 ) -> KpiEvidence:
    """`years` = (year, available_on) pairs; `values` = the team's KPI value per year (missing = no value)."""
    after = max((y for y, available_on in years if set_on < available_on <= held_date and y in values), default=None)
    if after is None or baseline_year not in values:
        return KpiEvidence(metric_id=metric_id, before_year=baseline_year, after_year=None, status="next_value",
                           direction=None)
    before_v, after_v = values[baseline_year], values[after]
    if change_is_zero(before_v, after_v):
        direction = "same"
    elif (after_v > before_v) == (better == "higher"):
        direction = "better"
    else:
        direction = "worse"
    return KpiEvidence(metric_id=metric_id, before_year=baseline_year, after_year=after, status="available",
                       direction=direction)


def q12_evidence(ranking_survey: tuple[str, date], focus_items: Sequence[str], held_date: date,
                 surveys: Sequence[tuple[str, date]], passes_min_n: Callable[[str], bool]) -> list[Q12Evidence]:
    """`surveys` = (survey_id, date) pairs. Uses the latest qualifying survey; empty when there is none."""
    r_id, r_date = ranking_survey
    newer = sorted((d, s) for s, d in surveys if r_date < d <= held_date and passes_min_n(s))
    if not newer:
        return []
    after = newer[-1][1]
    return [Q12Evidence(item_id=i, before_survey_id=r_id, after_survey_id=after) for i in focus_items]


def model_view(kpi: KpiEvidence | None, q12: Sequence[Q12Evidence]) -> dict:
    """The only evidence review_summary receives: no values, no years, no survey ids."""
    return {"kpi": {"status": kpi.status, "direction": kpi.direction} if kpi else None,
            "q12_items": [e.item_id for e in q12]}
