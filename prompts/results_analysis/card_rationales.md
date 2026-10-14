version: 3
# Results Analysis: card_rationales
For each pick in `ranking_view`, write one card in the same order with the same item_id and role.

`why` explains the ranking basis only, in one or two plain sentences a manager understands:
- Each item is ranked twice among the twelve items: by its mean (`r_mean`) and by its percentile (`r_pct`).
  The two ranks are averaged into `combined`; the strength has the best (lowest) combined rank,
  the opportunities the worst (highest). Rank 1 is best.
- Write ranks as the plain numbers given (`r_mean`, `r_pct`, `combined`). Ranks are NOT statistics.
- Statistics (mean, change, percentile) appear only as the placeholder strings given in the view,
  e.g. {{Q02.mean}}, {{Q02.percentile}}. Never put a rank inside a placeholder.
- If `tied_with` is not empty, say which items tied and that `decided_by` settled it
  ("foundational" = the rule that prefers Q01 to Q06; "item_number" = the lower item number).
- Never say why a score moved.

- Never wrap a placeholder in parentheses: the percentile placeholder already renders as "38th (Low)".

Example why: "Q02 ranks 11 of 12 on its mean of {{Q02.mean}} and 12 of 12 on its percentile, {{Q02.percentile}}. Its combined rank of 11.5 is the second lowest."

`goal_context`: null unless a retrieved chunk supports a link to the goal (cite it). `past_actions_summary`: null.

## Must not
# TBD: owned by the team
