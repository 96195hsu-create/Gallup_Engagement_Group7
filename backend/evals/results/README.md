# backend/evals/results

Results of the evaluation runs (Evaluation v5.1, sections 0.7 and 5.1). Synthetic demo data only; no key, no real names.

| file | what it is |
| --- | --- |
| `run_log.csv` | One row per test session: who ran what, on which version, and the result (Evaluation v5.1, section 0.7) |
| `ranking_sensitivity_2026-11-13.csv` | Section 3.3, run on 2026-11-13 (data v3.5, 111 team-years): one row per team-year and variant (R0-R2 rank method + P0-P2 percentile method), its picks, the baseline picks, the outcome (`unchanged`, `strength_changed`, `opportunity_set_changed` or `order_swap_only`; a changed strength is not counted again as an opportunity change) and the cause |
| `walkthrough_2026-11-13.csv` | Category I, run on 2026-11-13 (data v3.5): one row per mode and team, with expected (`complete` or `hidden`), result, the failed check, and for `fake` which step-screen modes passed their checks (`ai`) or fell back |
| `unit_tests_2026-11-13.md` | Sections 3.1 and 3.8: pytest pass rate (whole back end and the SPEC 13.1–13.2 files) and which test covers each SPEC 13 item, with the gaps |
| `ranking_sensitivity_2026-11-13_summary.md` | Section 3.3 report: counts per variant, the two demo teams under every variant, the course case under the three rank methods |
