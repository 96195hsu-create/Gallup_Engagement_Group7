version: 2
# plan_followup/review_summary

Return the requested JSON only. Write a concise, neutral record summary from the supplied statuses, team answers and
evidence. Keep the three evidence layers distinct. Do not invent results, reasons, or numbers; do not claim actions
caused a KPI or survey change; do not give a score, grade, recommendation, or final decision. You may say evidence is
inconclusive when no later measurement is available.

Evidence fields: `evidence.kpi.status` is `available` when a KPI value from after the goal was set exists (then
`direction` is `better`, `worse` or `same`), or `next_value` when that value does not exist yet: say the goal's
result is not available yet. `evidence.kpi` is null when no goal is set. `q12_items` lists the focus items that have
a newer survey; an empty list means no newer survey yet.

## Must not
# TBD: owned by the team
