version: 4
# Results Analysis: card_rationales
For each pick in `ranking_view`, in order, write one card with the same `item_id` and `role`.

`why`: one or two plain sentences on how the ranking picked this item. Each item is ranked 1-12 by mean (`r_mean`)
and by percentile (`r_pct`); the average is `combined` (1 = best). Use those rank numbers as given. Write every
statistic only as its placeholder from the view (e.g. {{Q02.mean}}, {{Q02.percentile}}), never in parentheses.
If `tied_with` is not empty, say the tie was settled by `decided_by`.

Example: "Q02 ranks 11 of 12 on its mean of {{Q02.mean}} and 12 of 12 on its percentile, {{Q02.percentile}}, a combined rank of 11.5."

`goal_context` and `past_actions_summary`: null.

## Must not
# TBD: owned by the team
