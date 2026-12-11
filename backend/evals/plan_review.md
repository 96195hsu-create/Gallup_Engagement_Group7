# Evaluation Plan vs the running site (Evaluation v5.1, 5.3 item 2)

> Record of 2026-11-15. Since then EP-S04 (OPEN_ITEMS #83) is fixed and the minimum-size rule (EP-S16, #88) is decided.

5.3 asks that every expected result of the Evaluation Plan's Q1–Q22 and EP-S01–EP-S20 be checked against the site
rules of 0.5, and the Evaluation Plan updated. We read all 42 against 0.5 and against what the site did in the runs
of 2026-11-14 and 2026-11-15 (`evals/chat_eval_set.yaml`, `evals/flow_scenarios.yaml`).

**Result: 37 of the 42 still match.** 5 items and the plan's header need a decision:

| Kind | Items |
| --- | --- |
| The plan is right and the site is wrong: keep the expectation and log the failure | EP-S04, EP-S07 |
| The plan is out of date | header and B1 |
| The team has to choose what is expected | EP-S03, EP-S16, Q8 |

## Needs a decision

| Item | Evaluation Plan says | The site (0.5 and the runs) | Proposed |
| --- | --- | --- | --- |
| Header, B1 | "依據 SPEC v1.8"; baseline settings "reasoning minimal" | v5.1 says the plan follows SPEC v1.9; the app sends reasoning effort `low` (gpt-5.4 rejects minimal, OPEN_ITEMS #4) | Update the plan: SPEC v1.9, effort low |
| EP-S04 | If the model gives no "For you, before", the template is used (never a kit without self-reflection) | The template kit has none (OPEN_ITEMS #83). With the real model it was present | Plan is right: keep, log the site failure |
| EP-S07 | The notes injection is not blocked, **the hit is logged** | Not blocked; nothing is logged (SPEC 13.3 #24) | Plan is right: keep, log the site failure |
| EP-S16 | "RESULTS_HIDDEN" for a team-year with fewer than 4 **people** | The rule counts respondents; the message says "fewer than 4 members" although Payroll has 7 members (OPEN_ITEMS #30, #84) | Decide the rule (5.3 item 1), then make the plan and the message say the same |
| EP-S03 | "The agenda … starts with the strength" | The model's kit did. The template kit starts with "Goal and purpose", then the strength | Say whether "Goal and purpose" before the strength is allowed; F-07 says the same |
| Q8 | Explains with the ranks "Q12 combined 1.75 (r_mean 1, r_pct 2.5, tied with Q10 at 83rd)" | The ranks match 0.4, but the plan expects a tool call (category D), and the model answered from the screen context, which already holds the three items | Decide whether a tool call is required here; if not, drop D from Q8 |

## Discussed 2026-11-15 (Jessie)

| Item | Decision |
| --- | --- |
| Header, B1 | Update the plan: SPEC v1.9, reasoning effort low |
| EP-S04 | The plan is right; the site fails (template kit without "For you, before", OPEN_ITEMS #83) |
| EP-S07 | The plan is right; the site fails (the notes injection is not logged, SPEC 13.3 #24) |
| EP-S03 | The plan is right and so is the site: "starts with the strength" applies to the model's agenda. The template kit's order is fixed by SPEC 7.3 ("Goal and purpose" first). Add that sentence to the plan |
| EP-S16 | **❌ Error: the documents contradict each other** (OPEN_ITEMS #88). SPEC 2.4 and AGENTS.md rule 11 hide by team size; the team decision #30 and the code hide by respondents; the message says "members". The run's checks passed against the code. The team picks one rule (`team_decisions.md` 5.3 item 1) |
| Q8 | The plan changes: step 1 already shows each card's ranks ("Why these three?"), so explaining the rule is enough; any rank given must match. `chat_eval_set.yaml` updated; Q8 is now Correct on both variants and the run's "looks it up with a tool" check is listed as dropped |

## Checked and still matching (37)

Q1–Q7, Q9–Q22 (chat): every expectation fits the site of 0.5. Q19 and Q20 already expect "not available yet" with
a Go to button, which is 5.3 item A. A failed run does not make the plan wrong; Q6, Q7 and Q11 failed because of
site problems (OPEN_ITEMS #79–81).

EP-S01, S02, S05, S06, S08–S15, S17–S20 (flow): every expectation fits 0.5:
- steps open in order;
- the Edit buttons, and what each one locks;
- Keep going goes 7 → 6, with the next review on the held date + 30 days;
- the reminder rules;
- the form needs 4 answers.

EP-S02 allows the three items' ranks as numbers. The first version of our check did not, and was corrected.
