# Benchmark (Part 2), 2026-11-14

Evaluation v5.1, Part 2. Method C (EnvolAI) ran all six data packages C01–C06; method B (one fixed prompt) ran C01,
as 2.7 sets for this round. Method A (manual, timed) is not run yet; the team will plan it later. Team Customer
Success (T008), data v3.5, gpt-5.4 on gw-sb-07 (Responses API, the app's settings), branch `eval-automated-tests`.

| run | command | files |
| --- | --- | --- |
| C (EnvolAI) | `uv run python scripts/benchmark_c.py --llm real` | `benchmark_c_checks_2026-11-14.csv`, `benchmark_c_calls_2026-11-14.csv` |
| B (one fixed prompt, `evals/benchmark_b_prompt.md` v1) | `uv run python scripts/benchmark_b.py` | `benchmark_b_checks_2026-11-14.csv`, `benchmark_b_calls_2026-11-14.csv` |

Each check compares the output with the package's answer key (section 2.5, ⑦) and is pass or fail. Both methods got
the same inputs at the same release points (2.4): B was given the Q12 snapshot and the Gallup passages that C's kit
received. The deliverables, the blind scoring sheet and its key are in `data/benchmark/` (git-ignored, because they
hold Q12 item text and Gallup quotes).

Where 2.5 leaves something open, the script chooses as follows (comments in `scripts/benchmark_c.py`):
- C03: three form votes (2.5 gives none).
- C04: the commitment goes In progress on D21 (implied by the team's D30 answer).
- C05: the manager keeps the AI's due date, else sets 2026-11-05.
- C06: filler answers for the first review (2.5 gives only its statuses).

## Results (section 2.8 table)

| Package / id | Metric | Method A | Method B | Method C |
| --- | --- | --- | --- | --- |
| C01 / B-S31 | Objective checks passed | not run | 8 / 10 | 36 / 37 |
| C01 / B-S31 | Active time (minutes) | not run | not measured | not measured |
| C01 / B-S31 | Deliverable quality (1–5) | not run | to score (blind sheet) | to score (blind sheet) |
| C01 / B-S31 | Critical errors | not run | 2: extra agreed commitments; a team member named in the review summary | 1: extra agreed commitments |
| C01 / B-S31 | Tokens in / out, calls, model time | – | 14,606 / 1,213, 4 calls, 12.9 s | 14,738 / 3,220, 7 calls, 29.3 s |
| C02 / B-S32 | Objective checks passed | – | – | 44 / 44 |
| C02 / B-S32 | Tokens in / out, calls, model time | – | – | 21,419 / 4,575, 10 calls, 39.6 s |
| C03 / B-S33 | Objective checks passed | – | – | 28 / 28 |
| C03 / B-S33 | Tokens in / out, calls, model time | – | – | 13,715 / 2,565, 5 calls, 22.9 s |
| C04 / B-S34 | Objective checks passed | – | – | 44 / 45 |
| C04 / B-S34 | Tokens in / out, calls, model time | – | – | 16,771 / 3,694, 8 calls, 34.0 s |
| C05 / B-S35 | Objective checks passed | – | – | 34 / 35 |
| C05 / B-S35 | Tokens in / out, calls, model time | – | – | 14,749 / 3,235, 7 calls, 29.5 s |
| C06 / B-S36 | Objective checks passed | – | – | 50 / 50 |
| C06 / B-S36 | Tokens in / out, calls, model time | – | – | 19,965 / 3,926, 9 calls, 34.6 s |

Denominators are the checks actually run (2.6). B and C have different numbers of checks: B makes only the four
deliverables of 2.3, while C also runs the site's own steps (invitation, form, reminders, review, history).
No overall winner is claimed (2.6).

## What failed (recorded in `spec/OPEN_ITEMS.md`, not fixed)

1. **#75: one agreement becomes several "agreed" commitments.** This happened in C01, C04 and C05 with method C, in
   two separate runs, and in C01 with method B.
   - C01: "Collect examples" and "Record whether it happens" were listed next to the one agreed action.
   - C04: "Confirm the timing".
   - C05: "Highlight examples of high-quality support" and "Assign an owner".

   The manager removes the extra rows before confirming (the script does this), so the later steps passed.
2. **#76: an absurd AI due date is not blocked.** In the first C run, Organize notes suggested 4494-11-11 for C01.
   It was marked as a suggestion and did not come back in the later runs.
3. **#77: a commitment quoting "not agreed" would pass the output check.** Found with a test answer; the real model
   kept the knowledge base as a suggestion in C02.
4. **#78: the plan check the manager sees differs from the answer keys.** The step 5 screen shows only "no owner" and
   "no due date"; the count warning and "No commitments yet…" are stored but not shown. On a draft with only AI
   suggestions, the back end counts the suggestions as commitments. In this run the AI made no suggestion in C03, so
   the C03 check passed; the test with a suggestion shows the gap.
5. **B named a team member in the review summary** ("Jordan Lee collected examples"). C replaces names before the model
   sees the text, so none of its summaries name anyone.

## What passed in C

| package | answer-key checks that passed |
| --- | --- |
| All | the three items (Q02; Q12, Q04); kit length; "For you, before" only when Q04 is ticked; the invitation without survey numbers |
| C01 | reminders 2026-11-05 and 2026-11-11 |
| C02 | the knowledge base only a suggestion; reminders 11-16 and 11-22, overdue 11-24; Keep going to 2026-12-14; the unfinished commitment carried over |
| C03 | three form answers show nothing; no commitment invented; "First, add at least one commitment."; closed with "no agreed action" |
| C04 | no reminders without a date; Edit locks steps 6 and 7; the commitment keeps its progress; reminders 11-05, 11-11 and 11-13 after Edit; the first record version kept |
| C05 | Done tracked next to In progress confirmed; no owner reminders |
| C06 | two commitments; the stated due date 2026-10-29 taken from the notes; reminders 10-22, 10-28, 12-07 and 12-13; no overdue once the list was done; the course not a commitment; only the open conversation carried over |
| All | Decision history without owner names |

## Not done in this round

- Method A (the timed manual session); so no time saving and no A vs C result.
- Active time for B and C: a script cannot measure a person's working time.
- The 1–5 quality scores: two raters score `data/benchmark/blind_sheet_2026-11-14.csv` without opening the key.
- An independent review of the answer keys (2.5) and of the word-search checks marked "human to confirm".
- B on C02–C06 (2.7: later).
