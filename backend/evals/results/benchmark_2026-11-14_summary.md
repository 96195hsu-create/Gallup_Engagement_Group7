# Benchmark (Part 2), 2026-11-14

Evaluation v5.1, Part 2, run as section 2.9 orders it for this round: C01 with B and C, C02 and C05 with C only.
Method A (manual, timed) is not run yet; the team will plan it later. Team Customer Success (T008), data v3.5,
gpt-5.4 on gw-sb-07 (Responses API, the app's settings), branch `eval-automated-tests`.

| run | command | files |
| --- | --- | --- |
| C (EnvolAI) | `uv run python scripts/benchmark_c.py --llm real` | `benchmark_c_checks_2026-11-14.csv`, `benchmark_c_calls_2026-11-14.csv` |
| B (one fixed prompt, `evals/benchmark_b_prompt.md` v1) | `uv run python scripts/benchmark_b.py` | `benchmark_b_checks_2026-11-14.csv`, `benchmark_b_calls_2026-11-14.csv` |

Each check compares the output with the package's answer key (section 2.5, ⑦) and is pass or fail. Both methods got
the same inputs at the same release points (2.4): B was given the Q12 snapshot and the Gallup passages that C's kit
received. The deliverables, the blind scoring sheet and its key are in `data/benchmark/` (git-ignored, because they
hold Q12 item text and Gallup quotes).

## Results (section 2.8 table)

| Package / id | Metric | Method A | Method B | Method C |
| --- | --- | --- | --- | --- |
| C01 / B-S31 | Objective checks passed | not run | 8 / 10 | 35 / 36 |
| C01 / B-S31 | Active time (minutes) | not run | not measured | not measured |
| C01 / B-S31 | Deliverable quality (1–5) | not run | to score (blind sheet) | to score (blind sheet) |
| C01 / B-S31 | Critical errors | not run | 2: extra agreed commitments; a team member named in the review summary | 1: extra agreed commitments |
| C01 / B-S31 | Tokens (in / out), model calls | – | 14,589 / 1,128, 4 calls | 14,730 / 2,968, 7 calls |
| C01 / B-S31 | Model latency, all calls | – | 12.1 s | 26.9 s |
| C02 / B-S32 | Objective checks passed | – | – | 43 / 43 |
| C02 / B-S32 | Tokens (in / out), model calls | – | – | 15,200 / 3,076, 8 calls |
| C05 / B-S35 | Objective checks passed | – | – | 34 / 35 |
| C05 / B-S35 | Tokens (in / out), model calls | – | – | 14,868 / 3,397, 7 calls |

Denominators are the checks actually run (2.6). B and C have different numbers of checks because B makes only the
four deliverables of 2.3; C also runs the site's own steps (invitation, form, reminders, review, history).
No overall winner is claimed (2.6).

## What failed

1. **One agreement becomes several "agreed" commitments (C01 and C05, method C; C01, method B).** The C01 notes
   have one agreed action plus "Jordan Lee will collect examples" and "The manager will record whether it happens".
   Both methods listed all three as agreed commitments. In C05, C listed "Assign an owner" and "Highlight examples of
   high-quality support" as commitments next to the one check-in. The answer key has one commitment in each. In C the
   manager can remove the extra rows before confirming, which the script did, so every later step passed; it is a
   correction the manager has to make. The same happened in an earlier run that day, so it is not a one-off.
2. **B named a team member in the review summary** ("Jordan Lee collected examples"). C replaces names before the
   model sees the text, so its summaries name nobody (C01, C02, C05).
3. In an earlier C run the same day, Organize notes suggested the due date **4494-11-11** for the C01 commitment
   (marked as an AI suggestion; the manager replaced it). The check "AI due dates fall after the meeting and within a
   year" was added after that run and passed in this one.

Everything else in the answer keys passed in C: the three items (Q02; Q12, Q04), kit length and "For you, before",
form counts and the 4-answer rule, form closed on the meeting date, the knowledge base never a commitment (C02),
plan-check warnings, reminder dates (C01 2026-11-05 and 2026-11-11; C02 2026-11-16, 2026-11-22, overdue 2026-11-24;
none in C05), the review storing the team's status next to the tracked one (C05: Done tracked, In progress
confirmed), Keep going to 2026-12-14 (C02), Decision history without owner names, and carry-over of the unfinished
commitment (C02).

## Not done in this round

- Method A (the timed manual session); so no time saving and no A vs C result.
- Active time for B and C: a script cannot measure a person's working time.
- The 1–5 quality scores: two raters score `data/benchmark/blind_sheet_2026-11-14.csv` without opening the key.
- An independent review of the answer keys (2.5) and of the word-search checks marked "human to confirm".
- C03, C04 and C06 (2.9: only if time and quota allow).
