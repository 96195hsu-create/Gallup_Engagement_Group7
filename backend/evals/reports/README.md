# backend/evals/reports

The evaluation reports (Evaluation v5.1, sections 5.1 and 5.2), one file per date.

| file | what it is |
| --- | --- |
| `2026-11-14_ai_tests.md` | AI tests of 2026-11-14 (first run, older table format): the Evaluation Plan B1 table for `multi` and `baseline-1`, and every failed check |
| `2026-11-15_ai_tests.md` | AI tests of 2026-11-15 (`scripts/run_evals.py`): categories A–I in the 3.1 format (raw and final for C-multi and C-single, n, target, met, hard thresholds), tokens and latency, failed checks, stability of 5 items |
| `2026-11-15.md` | **The evaluation report** (5.2 outline): conclusion, scope, unit and feature tests, A–I, multi vs single prompt, benchmark, ranking, metrics, red team and user tests, cost, findings, limitations, what is left |
| `2026-11-15_findings.md` | Every problem found, most serious first: what the manager sees, how it was found, what the team has to decide (OPEN_ITEMS numbers) |
| `2026-11-16_ai_tests.md` | AI tests of 2026-11-16, chat set after the medium fixes and the few-shot examples (chat prompt v5), `multi` only, Q21 rerun with the item-meaning check: A–I; B 3/3, G final 0 |
| `2026-11-30_ai_tests.md` | AI tests of 2026-11-30: the chat set on `multi` with the prompts and checks of that day (#101–#103), run by Claude Code on the owner's instruction |
| `2026-11-30-holdout_ai_tests.md` | The 26 holdout items of 2026-11-30 on Fulfillment - Night (T010), frozen before the one run |
| `2026-12-02_ai_tests.md` | AI tests of 2026-12-02 at commit 6709886: the chat set and the flow scenarios on `multi` and `baseline-1`, run by Claude Code on the owner's instruction; Q22 was asked again after the fix of #111 and its rows replaced |
| `2026-12-02-holdout_ai_tests.md` | The 26 holdout items of 2026-12-02 on Fulfillment - Night (T010), on `multi` and `baseline-1`, run once |
| `2026-11-15-holdout_ai_tests.md` | The 8 holdout chat items (5.1) on both variants, same format as `2026-11-15_ai_tests.md`; the items are now used, so the next round writes new ones |
