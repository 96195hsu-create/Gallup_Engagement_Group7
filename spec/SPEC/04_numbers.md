> SPEC v1.5 (2026-10-19), section 4, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 4. Computation rules (code only)

Pure functions over typed inputs in `tools/`. Input type: `ItemStat {item_id, mean: Decimal | None, prev_mean: Decimal | None, percentile: int | None, n: int}`.

All arithmetic uses `Decimal` or `Fraction`. Floats MUST NOT be used for anything displayed or compared to a threshold. Read CSVs with `dtype=str` and convert with `Decimal(value)`. Ranks (method `average`) are multiples of 0.5; convert them with `Decimal(str(rank))`. **Rank text format** (for `r_mean`, `r_pct` and `combined`, everywhere they are shown or passed to a model): the exact value with trailing zeros removed ("3", "12", "2.5", "5.25"). Ranks are multiples of 0.5 and `combined` of 0.25, so no rounding is needed.

1. **Item mean** = (1·c1 + 2·c2 + 3·c3 + 4·c4 + 5·c5) / (c1+…+c5), unrounded; `None` if item n = 0.
2. **Change** = mean − previous survey's mean, unrounded; `None` if either is `None` or the previous survey is below MIN_N.
3. **Display rounding**: `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. The Decline threshold is compared with the **displayed** change. A displayed change can differ by 0.01 from the difference of two displayed means; this is expected.
4. **Overall mean** = unrounded mean of the 12 item means Q01 to Q12; `None` if any is `None`. Overall percentile = lookup with `OVERALL`.
5. **Percentile** = linear interpolation between the two nearest anchors of that item's curve (Decimal); outside the anchors use the end anchor's percentile; round to integer with ROUND_HALF_UP; clamp to 1 to 99. `None` if the mean is `None`.
6. **Band** from PERCENTILE_BANDS.
7. **Decline Indicator**: displayed change ≤ DECLINE_THRESHOLD. Never for Q00.
8. **Level score** = unrounded mean of the level's item means; `None` (shown as "Insufficient data") if any is `None`. Level change likewise. No level percentile; each level shows its lowest-percentile item (tie: lower mean, then lower item number).
9. **Results survey** = the survey of the cycle's ranking if the cycle has one, otherwise the current survey. Step 1, Survey overview, `get_item_view`, `fill_placeholders` and MIN_N all use the results survey.
   **MIN_N**: if the results survey's `n_respondents < MIN_N`, show `RESULTS_HIDDEN` instead of any number; compute and display no score, level, ranking or Decline Indicator; call no agent with that team's results. (The Orchestrator `classify` call and `gallup_qa` are still allowed; they receive no results.)
10. **Ranking** `rank_items(items) -> RankingResult`. Uses Q01 to Q12 of the survey given. **The Business Goal and the Decline Indicator MUST NOT affect ranking or tie-breaks.**
    1. Eligible: Q01 to Q12 with both mean and percentile. Others go to `excluded` and show "Insufficient data".
    2. `r_mean` = rank of mean, highest = 1, method `average`. `r_pct` = rank of the integer percentile, highest = 1, method `average`. Ranks are computed once over all eligible items.
    3. `combined = (r_mean + r_pct) / 2`; lower is better. A tie means exactly equal `combined`.
    4. **Strength** = lowest `combined`. Tie-break: (a) foundational items Q01 to Q06 first; (b) lower item number.
    5. **Opportunity 1** = highest `combined` among the items not picked; **opportunity 2** = highest among those still not picked. Same tie-break.
    6. Fewer than 3 eligible items: fill in the order strength, opportunity 1, opportunity 2; empty slots show "Insufficient data".
    7. Each `Pick {item_id, decided_by: "no_tie"|"foundational"|"item_number", tied_with: [item_id]}`. `tied_with` = the other candidates that had the same `combined` when this pick was made (excludes the pick itself). `decided_by` = the first tie-break rule that left one candidate.
11. **Plan check** `check_plan(rows: list[CommitmentIn], first_review_date) -> PlanCheck`, `CommitmentIn {key: str (row index), owner_name, owner_is_manager: bool, due_date}`:
    - Code sets `owner_is_manager = is_manager(owner_name, manager_name)`: true when `owner_name`, trimmed and case-insensitive, equals the manager's full name, equals the manager's first name (first space-separated token), or is one of "me", "i", "manager". The model never sets it.
    - With zero rows: `manager_share = 0`, flags = `[no_commitments]` plus `no_review_date` if applicable, and `plan_check_text` is not called (template text is used).
    - Flags: `manager_heavy` if manager-owned / all > MANAGER_SHARE_FLAG; `missing_owner` and `missing_due_date` per row; `count_out_of_range` (warning) outside 3 to 4; `no_review_date`.
    - `PlanCheck {manager_share: Decimal, manager_count, count, flags: [Flag{code, key | None}]}`.
    - Code recomputes it on every save of the meeting draft and again at Confirm.
12. **KPI evidence** `kpi_evidence(goal, held_date) -> KpiEvidence`: `before` = the goal's baseline year. `after` = the latest business year with `available_on > goal.set_on` and `available_on ≤ held_date`. None → `status = "next_annual_update"`, `direction = None`. Otherwise `direction` by the metric's `better`.
13. **Q12 evidence** `q12_evidence(cycle, held_date)`: let R be the cycle's ranking survey. If a survey with `date > R.date` and `date ≤ held_date` exists and passes MIN_N, one `Q12Evidence` for the cycle's focus item, `before` = R, `after` = the newest such survey. Otherwise empty.
    - **Evidence values** `evidence_values(kpi_evidence, q12_evidence, team_id) -> dict[str, str]`: display strings keyed `kpi.before`, `kpi.after` (absent when not available), `<item>.before`, `<item>.after`, `<item>.change` (for example `Q02.after`). The Review screen shows these for the current review draft (computed live) and for confirmed reviews (from frozen values). They never appear in model input or output. When not available, the screen shows `NEXT_ANNUAL_UPDATE`. Note: `GOAL.latest` (9.3) is the latest year available on `today()` and is used only on step 1 and in chat; review evidence always uses `kpi_evidence`.
14. **Product success measures** `compute_product_kpis()` over all teams with a ranking survey at or above MIN_N; Metrics page; labelled "Simulated demo data". A plan = a cycle with a current meeting record.
    - Conversation rate = teams with a meeting record whose `meeting_date` is within KPI_CONVERSATION_DAYS after the date of the survey its cycle was ranked on / all those teams.
    - Shared ownership rate = plans with at least one non-retired commitment where `owner_is_manager` is false / all plans.
    - Review completion rate (TBD, framework defaults): window = from the current survey date to `today()`. A review is due on the cycle's `next_review_date` at the time (rescheduling via "Reschedule review" moves it). Not-yet-due reviews are excluded. Due = completed if a review record with that `scheduled_date` exists; otherwise not completed.
