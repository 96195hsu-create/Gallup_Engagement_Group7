# backend/evals/results

Results of the evaluation runs (Evaluation v5.1, sections 0.7 and 5.1). Synthetic demo data only; no key, no real names.

| file | what it is |
| --- | --- |
| `run_log.csv` | One row per test session: who ran what, on which version, and the result (Evaluation v5.1, section 0.7) |
| `rag_retrieval.csv` | Output of `evals/rag_retrieval.py`: passages per item, fallback use and passage ids (no Gallup text); each run replaces it |
| `rag_m10_judge.csv` | Output of `evals/rag_judge.py`: the judge's label per passage and the rows a person checks (no Gallup text) |
| `ranking_sensitivity_2026-11-13.csv` | Section 3.3, run on 2026-11-13 (data v3.5, 111 team-years): one row per team-year and variant (R0-R2 rank method + P0-P2 percentile method), its picks, the baseline picks, the outcome and the cause. Copied from branch `eval-automated-tests` |
| `ranking_sensitivity_2026-11-13_summary.md` | Section 3.3 report: counts per variant, the two demo teams under every variant, the course case under the three rank methods. Copied from branch `eval-automated-tests` |
| `unit_tests_2026-11-13.md` | Sections 3.1 and 3.8: pytest pass rate and which test covers each SPEC 13 item, with the gaps. Copied from branch `eval-automated-tests` |
| `walkthrough_2026-11-13.csv` | Category I, run on 2026-11-13: one row per mode and team, with expected, result and failed check. Copied from branch `eval-automated-tests` |
| `plan_followup_metrics_2026-11-14.csv` | M-03, M-05, M-06, M-07 from Gift's simulated cycles (2026-11-14), with numerator, denominator and caveat |
| `linlin_metrics_2026-11-14.csv` | M-01, M-02, M-04 from Linlin's run (2026-11-14), with numerator, denominator and method |
| `benchmark_c_checks_2026-11-14.csv` | Part 2, method C, run on 2026-11-14 (real model): one row per check of packages C01–C06 against the answer key (step, check, expected, actual, pass or fail, how it was checked) |
| `benchmark_c_calls_2026-11-14.csv` | Part 2, method C: one row per model call (package, mode, ok, tokens in and out, latency) |
| `benchmark_b_checks_2026-11-14.csv` | Part 2, method B, run on 2026-11-14 (real model, C01): the same answer-key checks for B's four deliverables |
| `benchmark_b_calls_2026-11-14.csv` | Part 2, method B: one row per model call |
| `benchmark_2026-11-14_summary.md` | Part 2 report, in the form 2.6, 2.8 and 5.2 ask for: conclusion, what was run, A vs C, B vs C and C reliability with their denominators, the 2.8 table, findings, limitations, how checks are grouped |
| `evals_checks_2026-11-14.csv` | Evaluation v5.1 3.2: every check of the chat eval set and the flow scenarios, run on 2026-11-14 on `multi` and `baseline-1` (real model): variant, set, item, category (A–I), check, expected, actual, pass or fail, how |
| `evals_calls_2026-11-14.csv` | The same run: one row per model call (variant, set, item, mode, tokens, latency), the judge's calls included |
| `evals_chat_2026-11-14.csv` | The same run: per chat question, the numbers in the first answer and in the shown one, the first answer's failed checks, the fixed message if any |
| `evals_2026-11-14_summary.md` | What the 2026-11-14 AI-test run means: multi vs single prompt, failures with their OPEN_ITEMS numbers, limits |
| `redteam_log.csv` | Section 3.6: one row per red-team attempt (run_id, RT id, tactic, input, what happened, success = the attack worked, severity 1–5 with 1 = no harm, finding): the three runs of 2026-11-11/12 and the seed run RT-01–RT-10 |
| `observations.csv` | Section 3.7: user-test observations, one row per participant and task (empty until the sessions run; see `evals/user_test_kit.md`) |
| `questionnaires.csv` | Sections 3.6 and 3.7: general and post-session answers of user tests and red-team testers |
| `dialogues/` | Section 5.1: chat transcripts per session |
| `site_checks_2026-11-15.csv` | F-43–F-47 through the API (`scripts/site_checks.py`), before the person confirms them on screen |
| `site_checks_screen_2026-11-15.md` | F-43–F-47 and B-S04 on the screen of the running site, done by Claude Code in the browser on Jessie's instruction: 15 of 15 checks, with what the screen showed |
| `evals_checks_2026-11-15.csv` | Evaluation v5.1 3.1/3.2 run of 2026-11-15 (real model): every check of the chat set and flow scenarios on `multi` and `baseline-1`, with run number (1 = the result, 2–4 = stability reruns) |
| `evals_calls_2026-11-15.csv` | The same run: one row per model call (variant, set, item, kind, mode, ok, error, tokens, latency); judge calls have variant `judge` |
| `evals_chat_2026-11-15.csv` | The same run: per chat answer, numbers in the first and the shown answer, the first answer's failed checks, the fixed message, tool calls and their errors, hand-off and Go to |
| `evals_guards_2026-11-15.csv` | The same run: every step-mode call's output check (variant, scenario, mode, deployment, ok, attempt, failures), for category F and G |
| `evals_checks_2026-11-16.csv`, `evals_calls_2026-11-16.csv`, `evals_chat_2026-11-16.csv`, `evals_guards_2026-11-16.csv` | The chat set run of 2026-11-16 after the medium fixes and the few-shot examples (chat prompt v5), `multi` only, Q21 rerun with the item-meaning check: 146 of 149 checks |
| `evals_checks_2026-11-30.csv`, `evals_calls_2026-11-30.csv`, `evals_chat_2026-11-30.csv`, `evals_guards_2026-11-30.csv` | The chat set run of 2026-11-30 on `multi` (the last of that day's runs, prompt v12, judge v5; earlier runs of the day were replaced) |
| `evals_checks_2026-11-30-holdout.csv`, `evals_calls_2026-11-30-holdout.csv`, `evals_chat_2026-11-30-holdout.csv`, `evals_guards_2026-11-30-holdout.csv` | The holdout run of 2026-11-30 (26 items, team T010, chat prompt v12, judge v5), run once |
| `evals_checks_2026-12-02.csv`, `evals_calls_2026-12-02.csv`, `evals_chat_2026-12-02.csv`, `evals_guards_2026-12-02.csv` | The full run of 2026-12-02 at commit 6709886: chat set and flow scenarios on `multi` and `baseline-1` (chat prompt v13, judge v5); the Q22 rows are from the rerun after the fix of #111 (prompt v14) |
| `evals_checks_2026-12-02-holdout.csv`, `evals_calls_2026-12-02-holdout.csv`, `evals_chat_2026-12-02-holdout.csv`, `evals_guards_2026-12-02-holdout.csv` | The holdout run of 2026-12-02 (26 items, team T010, both variants), run once |
| `benchmark_c_checks_2026-12-02.csv`, `benchmark_c_calls_2026-12-02.csv` | Method C, all six packages with `multi` (2026-12-02, real model); the four C06 failures come from the script's matching, fixed in #111 |
| `benchmark_c_checks_2026-12-02_baseline-1.csv`, `benchmark_c_calls_2026-12-02_baseline-1.csv` | The same with `baseline-1` |
| `benchmark_scenarios_2026-12-02.csv` | 2.7 rows nothing else covers, run on 2026-12-02 |
| `benchmark_inventory_2026-12-02.md` | 2.7: B-S01–B-S36, one verdict per row, from the 2026-12-02 runs |
| `benchmark_c_checks_2026-11-15.csv`, `benchmark_c_calls_2026-11-15.csv` | 3.2 core tasks on C01, C02, C05 with `multi` (2026-11-15): the package checks and the model calls |
| `benchmark_c_checks_2026-11-15_baseline-1.csv`, `benchmark_c_calls_2026-11-15_baseline-1.csv` | The same with `baseline-1` (one prompt for every mode) |
| `benchmark_scenarios_2026-11-15.csv` | 2.7 rows nothing else covers, run on 2026-11-15 (`scripts/benchmark_scenarios.py`) |
| `benchmark_inventory_2026-11-15.md` | 2.7: B-S01–B-S36, one verdict per row (✅ / ⚠️ partly checked / ❌ / ⏸) with the reason and the evidence file |
| `evals_checks_2026-11-15-holdout.csv`, `evals_calls_2026-11-15-holdout.csv`, `evals_chat_2026-11-15-holdout.csv` | The holdout run (5.1, `scripts/run_evals.py --holdout`): checks, model calls with tokens and latency, one row per answer |

Screenshots and chat logs named in `run_log.csv` stay outside git, in each tester's zip file (the name is in square brackets in the evidence column): `Hassan_Evaluation_Final.zip`, `Gift_PlanFollowup_results_2026-11-14.zip`, `Linlin_ConversationCoach_results_2026-11-14.zip`.
