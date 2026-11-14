# backend/evals/results

Results of the evaluation runs (Evaluation v5.1, sections 0.7 and 5.1). Synthetic demo data only; no key, no real names.

| file | what it is |
| --- | --- |
| `run_log.csv` | One row per test session: who ran what, on which version, and the result (Evaluation v5.1, section 0.7) |
| `ranking_sensitivity_2026-11-13.csv` | Section 3.3, run on 2026-11-13 (data v3.5, 111 team-years): one row per team-year and variant (R0-R2 rank method + P0-P2 percentile method), its picks, the baseline picks, the outcome (`unchanged`, `strength_changed`, `opportunity_set_changed` or `order_swap_only`; a changed strength is not counted again as an opportunity change) and the cause |
| `walkthrough_2026-11-13.csv` | Category I, run on 2026-11-13 (data v3.5): one row per mode and team, with expected (`complete` or `hidden`), result, the failed check, and for `fake` which step-screen modes passed their checks (`ai`) or fell back |
| `unit_tests_2026-11-13.md` | Sections 3.1 and 3.8: pytest pass rate (whole back end and the SPEC 13.1–13.2 files) and which test covers each SPEC 13 item, with the gaps |
| `benchmark_c_checks_2026-11-14.csv` | Part 2, method C, run on 2026-11-14 (real model): one row per check of packages C01–C06 against the answer key (step, check, expected, actual, pass or fail, how it was checked) |
| `benchmark_c_calls_2026-11-14.csv` | Part 2, method C: one row per model call (package, mode, ok, tokens in and out, latency) |
| `benchmark_b_checks_2026-11-14.csv` | Part 2, method B, run on 2026-11-14 (real model, C01): the same answer-key checks for B's four deliverables |
| `benchmark_b_calls_2026-11-14.csv` | Part 2, method B: one row per model call |
| `benchmark_2026-11-14_summary.md` | Part 2 report, in the form 2.6, 2.8 and 5.2 ask for: conclusion, what was run, A vs C, B vs C and C reliability with their denominators, the 2.8 table, findings, limitations, how checks are grouped |
| `evals_checks_2026-11-14.csv` | Evaluation v5.1 3.2: every check of the chat eval set and the flow scenarios, run on 2026-11-14 on `multi` and `baseline-1` (real model): variant, set, item, category (A–I), check, expected, actual, pass or fail, how |
| `evals_calls_2026-11-14.csv` | The same run: one row per model call (variant, set, item, mode, tokens, latency), the judge's calls included |
| `evals_chat_2026-11-14.csv` | The same run: per chat question, the numbers in the first answer and in the shown one, the first answer's failed checks, the fixed message if any |
| `evals_2026-11-14_summary.md` | What the 2026-11-14 AI-test run means: multi vs single prompt, failures with their OPEN_ITEMS numbers, limits |
| `ranking_sensitivity_2026-11-13_summary.md` | Section 3.3 report: counts per variant, the two demo teams under every variant, the course case under the three rank methods |
