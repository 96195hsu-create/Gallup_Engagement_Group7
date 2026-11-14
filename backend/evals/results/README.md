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

Screenshots and chat logs named in `run_log.csv` stay outside git, in each tester's zip file (the name is in square brackets in the evidence column): `Hassan_Evaluation_Final.zip`, `Gift_PlanFollowup_results_2026-11-14.zip`, `Linlin_ConversationCoach_results_2026-11-14.zip`.
