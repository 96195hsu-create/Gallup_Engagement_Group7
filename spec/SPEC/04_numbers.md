> SPEC v1.7 (2026-10-22), section 4 Computation rules. Verbatim team text; do not reword.

## 4. Computation rules (back end, code only)

These are pure functions over typed inputs in `tools/`. Input type: `ItemStat {item_id, mean: Decimal | None, prev_mean: Decimal | None, percentile: int | None, n: int}`.

- All arithmetic uses `Decimal` or `Fraction`. Floats MUST NOT be used for anything displayed or compared to a threshold.
- CSVs are read with `dtype=str`.
- Ranks (method `average`) are multiples of 0.5, and `combined` is a multiple of 0.25. The **rank text format** is the exact value without trailing zeros ("1", "2.5", "1.75", "10.5").

1. **Item mean** = (1·c1 + 2·c2 + 3·c3 + 4·c4 + 5·c5) / (c1+…+c5), unrounded. `None` if n = 0.
2. **Change** = mean − previous survey's mean, unrounded. `None` if either is `None`, or if the previous survey fails MIN_N.
3. **Display rounding**: `quantize(Decimal("0.01"), ROUND_HALF_UP)`. The Decline threshold is compared with the **displayed** change.
4. **Overall mean** = unrounded mean of the 12 item means Q01 to Q12. `None` if any is `None`.
5. **Synthetic Benchmark** (computed by the build script and stored in `benchmarks`).
   - For a survey S and an item X (Q00 to Q12, or `OVERALL`), let M = the list of unrounded means of X in S over all teams with at least MIN_N respondents and a mean.
   - A team's percentile = (number of values in M that are ≤ its mean) ÷ |M| × 100, rounded ROUND_HALF_UP to an integer, clamped to 1 to 99.
   - Teams below MIN_N get no percentile and are not in M.
6. **Band** from PERCENTILE_BANDS.
7. **Decline Indicator**: displayed change ≤ DECLINE_THRESHOLD. Never for Q00.
8. **Level score** = unrounded mean of the level's item means. `None` ("Insufficient data") if any is `None`. Level change is computed the same way.
   - There is no level percentile. Each level shows its lowest-percentile item (tie: lower mean, then lower item number).
9. **Results survey** = the survey of the cycle's ranking if it has one, otherwise the current survey. Step 1, Survey overview's default comparison and `fill_placeholders` use it.
   - **MIN_N**: if a team-survey has fewer respondents (`n_respondents`) than MIN_N, every screen shows `RESULTS_HIDDEN` instead of that survey's numbers. This covers scores, levels, percentiles, ranking, the Decline Indicator and distributions.
   - No agent and no sandbox receives those numbers.
   - The chat still runs and answers from the data that remains.
10. **Ranking** `rank_items(items) -> RankingResult` on Q01 to Q12 of one survey. **The Business Goal and the Decline Indicator MUST NOT affect ranking or tie-breaks.**
    1. Eligible items: Q01 to Q12 with both a mean and a percentile. The others go to `excluded` ("Insufficient data").
    2. `r_mean` = rank of the unrounded mean, highest = 1, method `average`. `r_pct` = rank of the percentile, highest = 1, method `average`. Both are computed once over the eligible items.
    3. `combined = (r_mean + r_pct) / 2`; lower is better. A tie means exactly equal `combined`.
    4. **Strength** = lowest `combined`. Tie-break: (a) Q01 to Q06 first; (b) lower item number.
    5. **Opportunity 1** = highest `combined` among the rest. **Opportunity 2** = highest among those still left. Same tie-break.
    6. Fewer than 3 eligible items: fill strength, opportunity 1, opportunity 2 in that order. Empty slots show "Insufficient data".
    7. Each pick is `Pick {item_id, decided_by: "no_tie"|"foundational"|"item_number", tied_with: [item_id]}`.
11. **Plan check** `check_plan(rows: list[CommitmentIn], first_review_date) -> PlanCheck`, with `CommitmentIn {key, owner_member_id | None, owner_is_manager, due_date | None}`.
    - `owner_is_manager` comes from `team_members.is_manager` of the chosen owner (false when there is no owner).
    - Flags:
      - `no_commitments`: zero rows. Only `no_review_date` may then be added, and `manager_share` = 0.
      - `manager_heavy`: rows > 0 and manager-owned / all > 0.5.
      - `missing_owner`.
      - `missing_due_date`.
      - `count_out_of_range`: outside 3 to 4.
      - `no_review_date`.
    - All flags are **warnings**. None of them blocks "Confirm meeting record" (5.2).
    - The plan check runs on every save of the meeting draft and at Confirm.
12. **KPI evidence** `kpi_evidence(goal, held_date) -> KpiEvidence`:
    - `before` = the goal's baseline year;
    - `after` = the latest year with `available_on > goal.set_on` and `≤ held_date`;
    - no such year → `status = next_value`.
13. **Q12 evidence** `q12_evidence(cycle, held_date)`: one `Q12Evidence` per focus item, if a survey dated after the ranking survey and on or before `held_date` exists and passes MIN_N.
    - `evidence_values(...)` returns the display strings (`kpi.before`, `kpi.after`, `<item>.before`, `<item>.after`, `<item>.change`).
    - They are shown on step 7 and frozen in the review record. They never reach a model.
    - The step 7 KPI line reads "{before} before · {after} now" or "{before} before · " + `NEXT_VALUE`.
14. **Product success measures** `compute_product_kpis()` (Demo 1 page; Demo 0 computes them in tests only). A plan = a cycle with a current meeting record.
    - **Conversation rate** = teams with a meeting record whose `meeting_date` is within KPI_CONVERSATION_DAYS after their ranking survey's date ÷ teams whose current survey passes MIN_N.
    - **Shared ownership rate** = plans with at least one confirmed, non-retired commitment owned by someone other than the manager ÷ all plans.
    - **Review completion rate** = reviews due in the observation window and completed ÷ reviews due in the window.
      - A rescheduled review uses its new date.
      - Reviews not yet due are excluded.
      - An overdue review without a review record counts as not completed.
      - Window = from the current survey date to `today()` (TBD).
15. **Reminders** `schedule_reminders(cycle_id)`.
    - When it runs: at Confirm meeting record and Confirm review; on every progress, due-date, owner or toggle change; on every `today()` change; and when a cycle closes.
    - It deletes the cycle's reminder rows. If the cycle is still active, it then writes:
      - for each open commitment (5.3.9) **with an owner and a due date**: `due_7d` (due − 7 days), `due_1d` (due − 1 day) and `overdue` (the day after due);
      - `monday_summary` for each Monday from `today()` up to `next_review_date`, while the cycle has open commitments.
    - Owner kinds are written only if `owner_reminders_on`; the summary only if `monday_summary_on`.
    - A reminder is shown in the app on or after its date. It uses the fixed template text (6.4).
    - Nothing is emailed; the `notifications/` module has only a no-op sender.
