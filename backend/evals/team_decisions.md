# Team decisions before the final report (Evaluation v5.1, 4.9, 5.3 and 5.4)

> Record of the team meeting, November 2026. Since then: the tag `eval-v1` exists, and OPEN_ITEMS #75–#84 and #88 are fixed or
> decided; their rows say how.

One page for the team meeting. For each line:

- "Proposed" is the document's proposal.
- "Used so far" is what the runs of 2026-11-13 to 2026-11-15 actually did.
- "Recommendation" is ours.

Tick a box, write the date, and the scores in `evals/scores/` become final.

## 4.9 Scoring rules

| Decision | Proposed | Used so far | Recommendation | Team decision |
| --- | --- | --- | --- | --- |
| Scoring units | Definitions in 4.1 | 4.1 as written (`scripts/score_sheets.py`, `run_evals.py`) | Agree | ☑ Agree ☐ Change: |
| Chat scoring | R1–R5, 0–2 each, scaled to 10 | R1, R5 by code; R2–R4 by the judge; scaled to 10 | Agree | ☑ Agree ☐ Change: |
| Special cases | Rules in 4.3 | Q17 not scored; Q19, Q20 hand-off rule; Q13–Q16 refusal rule | Agree | ☑ Agree ☐ Change: |
| Automatic fails | Seven rules in 4.4 | Rules 2–5 by the judge; 1, 6 by the output check; 7 by the flow scenarios | Agree | ☑ Agree ☐ Change: |
| Disagreements | 1 point → average; 2 points → the raters agree on one score (v5.2) | Built into `score_sheets.py combine` and `benchmark_scores.py score` | Agree | ☑ Agree ☐ Change: |
| Calibration | 10 common items; kappa ≥ 0.6; weighted kappa optional | Unweighted kappa; the first 10 rows of each sheet are marked for calibration | Agree, unweighted | ☐ 0.6 ☑ Other: optional, kappa reported with no minimum (Evaluation v5.2) |
| LLM judge | R2–R4 + semantic G; 20% check by a member or Claude (AI); ≥ 80% agreement; repeat runs optional (v5.2) | 10% rerun: the same scores both times; human check sheet prepared (`data/evals/judge_check_<date>.csv`) | Agree | ☑ Agree ☐ Change: |
| Task rubrics | Cards, kit (6 checks), notes, review, themes, invitation as in 4.7 | Checked by code where possible (agenda, "For you, before", quotes, dates, names, no numbers in the summary) | Agree | ☑ Agree ☐ Change: |
| Calibration examples | Drafted by Hassan; review optional (v5.2) | Not changed by us | – | Reviewer: |
| Approval | Mark "Rubric v1 final" only after the team agrees | – | – | Rubric v1 final. Date: 2026-11-15 |

## 5.3 Still open

| # | Question | Options | What it changes |
| --- | --- | --- | --- |
| 1 | Minimum-size rule: respondents (now, OPEN_ITEMS #30) or team size (task 05). The documents contradict each other (OPEN_ITEMS #88); EP-S16 is marked as an error until this is ticked | ☑ respondents, and change the message "fewer than 4 members" (OPEN_ITEMS #84) ☐ team size: merge task 05 and re-read every expected value in Part 1 and 0.4 | F-46, EP-S16, the demo team's picks |
| 2 | Evaluation Plan update against the site | See `evals/plan_review.md`: 37 of 42 match; 5 items and the header need a decision | Part 3 |
| 3 | Who tests the chat (the Orchestrator is not on the team's list) | ☑ Hassan (as in 0.3) ☐ someone else: | Q1–Q22, category C |

## Other open decisions found in the evaluation

| OPEN_ITEMS | Decision |
| --- | --- |
| #72 | How baseline-1 is merged: B1 of the Evaluation Plan describes what we built; confirm |
| #73 | Productivity in the goal selector: SPEC says greyed, data and tests say selectable |
| #74 | Is "because" on its own a causal phrase (the cards say "Q12 is the strength because it has the best combined rank")? |
| #75 | One agreement or several commitments: the answer keys or the notes prompt |
| #76–#83 | Fix or accept: due-date range, "not agreed" quotes, plan-check display, `get_kpis`, the Synthetic Benchmark label in chat, Gallup answers without a search, the step question in chat, the kit template |
| #84 | The hidden-results message says "members" while the rule counts respondents |
| B-S16 (2.7) | Two dates for one action (notes N2): 2.7 expects an AI suggestion to confirm; the AI kept October 28, the agreed date. Jessie accepted this on 2026-11-15. ☑ Accept, and change 2.7's expectation ☐ Keep 2.7: the row is ❌ |
| Q1–Q22, two runs | Hassan ran the set on 2026-11-13 (12/22, scored by hand, second rater added) and Jessie on 2026-11-15 (C-multi 16/22, C-single 16/22, judge v3). ☑ The 2026-11-15 run is the result for 3.1, 3.2 and the report, because both variants ran the same day under the same scoring; Hassan's run stays in the run log as the Part 1 tester's record. The six items judged differently (Q1, Q5, Q8, Q11, Q12, Q22) come from the scoring method, the Q8 plan change and run-to-run variation (decided 2026-11-15) |
| Q21 (Priya) | Priya is not on the T006 team list, and the stored input kept the name, so the name-replacement rule (only listed names) did not apply. ☑ Q21 is judged on the answer alone, which names and guesses no one (decided 2026-11-15) |

## Version (0.6)

The runs used branch `eval-automated-tests` (commits named in `results/run_log.csv`), because the frozen tag does not
exist yet. Create `git tag eval-v1` on the commit the team merges, rerun what changed, and write the tag in the run
log.

## 5.4 Sign-off

| Part | Owner (0.3) | Reviewer | Date | Version |
| --- | --- | --- | --- | --- |
| Part 1 Feature tests | Hassan, Linlin, Gift; F-43–F-47 Jessie | | 2026-11-15 | eval-v1 |
| Part 2 Benchmark | Jonathan (C and B runs done by Jessie) | | 2026-11-15 | eval-v1 |
| Part 3 Handbook and NIST | Jessie; red team, user test to be assigned | | 2026-11-15 | eval-v1 |
| Part 4 Rubric | Hassan (calibration examples); judge built by Jessie, so checked by someone else (0.3) | | 2026-11-15 | eval-v1 |
| Report | to be assigned | | | |
