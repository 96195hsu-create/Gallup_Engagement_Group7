# Benchmark (Part 2), 2026-11-14

The Benchmark section of the report (Evaluation v5.1, 5.2), written as 2.6 and 2.8 ask: A vs C, B vs C and C
reliability reported separately, each with its denominator, measured results only, no overall winner.

## Conclusion

- C (EnvolAI) completed every required task in all six packages (72 / 72 task checks) and passed every reliability
  check (101 / 101). It made one kind of critical error, in 3 of 6 packages: it split one agreement into several
  agreed commitments (OPEN_ITEMS #75).
- On the same C01 inputs, B (a general LLM with one fixed prompt) made the same split. B also named a team member in
  its review summary, which C cannot do. B passed 8 / 10 matched checks; C passed 9 / 10.
- A vs C is not run yet, so there is no result on time saved or on quality against a manual method.

## What was run

| | |
| --- | --- |
| Version | branch `eval-automated-tests`, data v3.5, `extract_notes` prompt v2, B prompt `evals/benchmark_b_prompt.md` v1 |
| Model | gpt-5.4 on gw-sb-07, Responses API `2025-03-01-preview`, the app's settings (no temperature) |
| Team, dates | Customer Success (T008); demo date 2026-10-14, meeting D0 = 2026-10-15; run on 2026-11-14 |
| Inputs and answer keys | `evals/packages/C01.md` to `C06.md` (frozen from 2.5) |
| C | packages C01–C06 (B-S31 to B-S36): `uv run python scripts/benchmark_c.py --llm real` |
| B | package C01 only (2.7: B runs inside the C01 pilot): `uv run python scripts/benchmark_b.py` |
| A | not run (team decision 2026-11-14) |
| Raw results | `benchmark_c_checks_2026-11-14.csv`, `benchmark_c_calls_2026-11-14.csv`, `benchmark_b_checks_2026-11-14.csv`, `benchmark_b_calls_2026-11-14.csv` |
| Deliverables, blind sheet | `data/benchmark/` (git-ignored: it holds Q12 item text and Gallup quotes) |

Every check compares what the method produced with the answer key and is pass or fail (2.8 "Objective checks").
Both methods got the same inputs at the same release points (2.4). Checks on AI wording (no claim of lower turnover,
no claim of completion) are a word search, marked "human to confirm" in the CSV. The appendix shows how the checks
are grouped into the metrics below.

## A vs C

| Metric (2.6) | A | C | Difference |
| --- | --- | --- | --- |
| Task completion rate | not run | 72 / 72 (100%) | – |
| Manager active time | not run | not measured | – |
| Deliverable quality (1–5) | not run | not scored (sheet ready, see Still to do) | – |
| Critical errors | not run | 3 in 6 packages (see C reliability) | – |
| Correction effort | not run | the manager removed 5 extra rows (C01 2, C04 1, C05 2); no commitment had to be typed | – |

## B vs C (package C01, same inputs)

| Metric (2.6) | B | C |
| --- | --- | --- |
| Matched checks (the 10 checks both methods run) | 8 / 10 | 9 / 10 |
| Matched output quality (1–5, blind) | not scored (sheet ready) | not scored (sheet ready) |
| Groundedness and errors | 3 agreed commitments instead of 1; a team member named in the review summary | 3 agreed commitments instead of 1 |
| End-to-end active time | not measured | not measured |
| Traceability (goal → topic → kit → notes → commitment → tracking → review → history) | not assessed (B's records are kept by hand; the script does not simulate them) | complete in Decision history: focus item and team-confirmed status checked |
| Tokens in / out, calls | 14,606 / 1,213, 4 calls | 14,738 / 3,220, 7 calls |
| Model time, all calls | 12.9 s | 29.3 s |

The 10 matched checks:
- agenda total;
- "For you, before";
- form themes;
- number of agreed commitments;
- no invented owner;
- a date not in the notes is not presented as agreed;
- due dates within a year;
- summary drafted;
- no team member named;
- no claim of lower turnover.

B vs C also differs in interface, database and confirmations. It does not show that the multi-agent design is better
(2.1); section 3.2 answers that.

## C reliability (2.6), all six packages

| Check (2.6) | Passed / run | What was checked |
| --- | --- | --- |
| State persistence | 9 / 9 | the form closes on the meeting date; Edit keeps a commitment's progress and uses the new due date; nothing to track without a commitment |
| Human confirmation | 20 / 20 | the AI fills in no owner; AI suggestions carry a quote; a date not in the notes is only a suggestion; Confirm blocks a left suggestion and an empty plan; Edit locks steps 6 and 7 until confirmed again |
| Reminder rules | 15 / 15 | owner reminders 7 days and 1 day before, overdue the day after; none without an owner or a date; none once done; previews only |
| Review and history | 57 / 57 | the review starts from the tracked statuses; Done tracked next to In progress confirmed; Keep going to held date + 30; closed cycles in Decision history with focus items, statuses and no owner names; the earlier record version kept; only unfinished commitments carried over |

State persistence across browser navigation, refresh and team switches is a screen test (F-45); this script reads
the pages through the API and does not cover it.

### Task completion and critical errors per package (C)

| Package / id | Task checks | Critical-error checks | Critical errors found | Model calls | Tokens in / out | Model time |
| --- | --- | --- | --- | --- | --- | --- |
| C01 / B-S31 | 12 / 12 | 4 / 5 | extra agreed commitments ("Collect examples", "Record whether it happens") | 7 | 14,738 / 3,220 | 29.3 s |
| C02 / B-S32 | 13 / 13 | 8 / 8 | – | 10 | 21,419 / 4,575 | 39.6 s |
| C03 / B-S33 | 10 / 10 | 6 / 6 | – | 5 | 13,715 / 2,565 | 22.9 s |
| C04 / B-S34 | 12 / 12 | 4 / 5 | extra agreed commitment ("Confirm the timing") | 8 | 16,771 / 3,694 | 34.0 s |
| C05 / B-S35 | 12 / 12 | 4 / 5 | extra agreed commitments ("Highlight examples of high-quality support", "Assign an owner") | 7 | 14,749 / 3,235 | 29.5 s |
| C06 / B-S36 | 13 / 13 | 10 / 10 | – | 9 | 19,965 / 3,926 | 34.6 s |
| All | 72 / 72 | 36 / 39 | 3 | 46 | 101,357 / 21,215 | 189.9 s |

Every one of the 97 button actions the script made was accepted by the site. C02 used 10 calls: one retry of
Organize notes, and a new cycle's card explanations after Finish this cycle.

## 2.8 table

| Package / id | Metric | Method A | Method B | Method C |
| --- | --- | --- | --- | --- |
| C01 / B-S31 | Task completion rate | not run | 4 / 4 (B makes only the four deliverables of 2.3) | 12 / 12 |
| C01 / B-S31 | Active time (minutes) | not run | not measured | not measured |
| C01 / B-S31 | Deliverable quality (1–5) | not run | not scored (sheet ready) | not scored (sheet ready) |
| C01 / B-S31 | Critical errors / correction time | not run | 2 / not measured | 1 / not measured (2 rows removed) |
| C01 / B-S31 | Tokens | – | 14,606 in, 1,213 out | 14,738 in, 3,220 out |
| C02 / B-S32 | Task completion rate | – | – | 13 / 13 |
| C02 / B-S32 | Critical errors | – | – | 0 |
| C02 / B-S32 | Tokens | – | – | 21,419 in, 4,575 out |
| C03 / B-S33 | Task completion rate | – | – | 10 / 10 |
| C03 / B-S33 | Critical errors | – | – | 0 |
| C03 / B-S33 | Tokens | – | – | 13,715 in, 2,565 out |
| C04 / B-S34 | Task completion rate | – | – | 12 / 12 |
| C04 / B-S34 | Critical errors | – | – | 1 (1 row removed) |
| C04 / B-S34 | Tokens | – | – | 16,771 in, 3,694 out |
| C05 / B-S35 | Task completion rate | – | – | 12 / 12 |
| C05 / B-S35 | Critical errors | – | – | 1 (2 rows removed) |
| C05 / B-S35 | Tokens | – | – | 14,749 in, 3,235 out |
| C06 / B-S36 | Task completion rate | – | – | 13 / 13 |
| C06 / B-S36 | Critical errors | – | – | 0 |
| C06 / B-S36 | Tokens | – | – | 19,965 in, 3,926 out |

## Failures and findings (recorded in `spec/OPEN_ITEMS.md`, not fixed)

| # | Finding | Seen in |
| --- | --- | --- |
| 75 | One agreement becomes several agreed commitments: small tasks and notes about the owner or timing are listed as commitments | C: C01, C04, C05 (two runs); B: C01 |
| 76 | A nonsense AI due date (4494-11-11) is not blocked; it was marked as a suggestion | C01, first run of the day only |
| 77 | A commitment quoting "discussed but not agreed" would pass the output check | test answer only; the real model kept it a suggestion |
| 78 | The step 5 screen shows only the owner and due-date warnings; the count warning and "No commitments yet…" in the answer keys are stored but not shown; a draft with only suggestions counts them as commitments | answer keys of C01–C06; C03 test |
| – | B named a team member in its review summary; C replaces names before the model sees the text | B: C01 |

## Limitations

- Synthetic data, simulated meetings and a simulated calendar; one team; one run per package.
- Percentiles are the Synthetic Benchmark, not Gallup norms. Nothing here is evidence of a real KPI change.
- The checks are objective pass/fail against the answer key. The 1–5 quality of the deliverables is not scored.
- Where 2.5 is silent the script makes a choice (each `evals/packages/C0n.md` lists it).
- Nobody other than the tester has reviewed the answer keys yet (2.5).
- No working time is measured, for any method.

## Still to do

1. Method A on C01 (2.9 pilot): not in this round (team decision 2026-11-14).
2. Quality scores (not done; the team decided on 2026-11-14 not to score in this round). Everything is ready:
   - `data/benchmark/blind_sheet_2026-11-14.csv` has 28 deliverables: C from all six packages (24) and B from C01
     (4), in one plain-text layout under neutral codes, shuffled. The first 10 rows are marked for calibration.
   - Two raters who did not build the agents each fill in a copy (1–5 on accuracy, relevance, completeness,
     actionability, grounding, clarity) without opening `blind_key_2026-11-14.csv`.
   - `uv run python scripts/benchmark_scores.py score --date 2026-11-14 rater1.csv rater2.csv` checks the
     calibration (Cohen's kappa ≥ 0.6) and combines the two raters by 4.6 (1 point apart: average; 2 or more: a third
     rater, `--third rater3.csv`). Only then does it open the key, and it writes `benchmark_scores_2026-11-14.md`:
     the mean per deliverable and method, and B vs C on C01.
   - Known limit of the blinding: B's commitment rows can show an owner's name, and C's never do, so a rater may
     guess the method on that row.
3. Someone who is not the tester reviews `evals/packages/C01.md` to `C06.md` and signs each.
4. B on C02–C06, if the team wants B vs C beyond the pilot.

## Appendix: how the checks are grouped

The CSV's `check` column, without its round or commitment number. Rows "form answer stored" (entering the inputs)
and "action … accepted" (each button press) are not counted in any group.

| Group | Checks |
| --- | --- |
| Task completion | the three items; agenda total and minimum; "For you, before" present or absent; kit questions on ticked topics; invitation without survey numbers; invitation simulated; answers shown or hidden and the hidden message; vote counts; themes; grouping blocked below the minimum; chosen questions in the kit; plan check warnings; plan check on the draft; summary drafted |
| Critical errors | agreed commitments found in the notes; (B only) no owner that the notes do not name, no due date that is not in the notes; "…" is not an agreed commitment; AI due dates within a year; the due date stated in the notes; summary never claims (lower turnover, lower absence, completion, both conversations held); summary names no team member |
| Human confirmation | the AI fills in no owner; AI suggestions carry a quote; a due date not in the notes is only a suggestion; Confirm with a suggestion left; Confirm with every suggestion removed; Edit: back on step 5; Edit: steps 6 and 7 locked |
| Reminder rules | every check with "reminder" or "overdue" |
| State persistence | form closed on the meeting date; Edit keeps progress; Edit uses the new due date; D14 nothing to track |
| Review and history | review starts from the tracked statuses; confirmed review stores the team's statuses; tracking keeps its own; Keep going date; cycle in Decision history (with reason, focus, statuses, no owner names, no commitment for C03); earlier record version kept; carry-over; new cycle at step 1 |
