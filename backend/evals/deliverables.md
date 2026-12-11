# What EnvolAI Evaluation v5.1 asks for, and where it is (2026-11-15)

> Record of 2026-11-15. Since then: the tag `eval-v1` exists (0.6), the minimum-size rule is decided (respondents, OPEN_ITEMS
> #88), Hassan is the chat's tester, and the full set was run again on 2026-12-02 (OPEN_ITEMS #111).

One row per requirement of the document. Status:
- **done**: done as the document asks;
- **done, lighter**: done with the lighter process the team agreed (Jessie, 2026-11-15), and labelled so in the report;
- **estimate**: no measurement, an estimate instead;
- **not done**: with the reason;
- **others**: assigned to another member in 0.3, not part of this branch.

## Part 0 Start here

| Requirement | Status | Where |
| --- | --- | --- |
| 0.6 freeze version `eval-v1` | not done: tag after the merge | `team_decisions.md` (Version) |
| 0.7 run record, one row per session | done | `results/run_log.csv` |

## Part 1 Feature tests

| Requirement | Status | Where |
| --- | --- | --- |
| F-01–F-42, F-48–F-51 | done by Hassan, Linlin, Gift: 40 of 46 pass | `results/run_log.csv` (rows from `main`) |
| F-43–F-47 (to be assigned) | done: API checks and on screen (screen by Claude Code) | `results/site_checks_2026-11-15.csv`, `results/site_checks_screen_2026-11-15.md`, `evidence/` (local) |

## Part 2 Benchmark

| Requirement | Status | Where |
| --- | --- | --- |
| 2.5 packages C01–C06, frozen | done | `packages/` |
| 2.5 ⑦ answer keys reviewed by a non-tester | done, lighter: decided with Jessie; the team signs | `packages/answer_key_review.md` |
| 2.9 C on C02 and C05 (C03, C04, C06 if time allows) | done: all six | `results/benchmark_c_checks_2026-11-14.csv` |
| 2.9 C01 pilot with A, B and C | B and C done; A not done | `results/benchmark_2026-11-14_summary.md` |
| 2.6 A vs C: completion, active time, quality, errors, correction | not done (method A); time is an estimate | report section 6, `pilot_c01_runbook.md` |
| 2.6 B vs C: matched quality, groundedness, active time, traceability, cost | done except active time (estimate) and B's traceability (B's records are kept by hand) | report section 6 |
| 2.6 C internal reliability | done | report section 6 |
| 2.7 scenario inventory B-S01–B-S36 | done | `results/benchmark_inventory_2026-11-15.md` |
| 2.8 quality 1–5, two blind raters | done, lighter: one AI rater, not blind; human raters dropped for this round | `scores/benchmark_quality_ai_2026-11-14.csv` |

## Part 3 Handbook and NIST

| Requirement | Status | Where |
| --- | --- | --- |
| 3.1 unit tests and categories A–I | done | `reports/2026-11-15_ai_tests.md`, report section 4 |
| 3.2 multi-agent vs single prompt, stability reruns | done | report section 5 |
| 0.3 chat eval set Q1–Q22 by its tester | done by Hassan on 2026-11-12: 12 of 22 pass | `results/run_log.csv`, `scores/hassan_chat_scores_2026-11-13.csv` |
| 3.3 ranking sensitivity | done | `results/ranking_sensitivity_2026-11-13*` |
| 3.4 kit and product metrics M-01–M-07 | done on simulated sessions: M-01, M-02, M-04 by Linlin; M-03, M-05–M-07 by Gift and by us | report section 7, `results/linlin_metrics_2026-11-14.csv`, `results/plan_followup_metrics_2026-11-14.csv` |
| 3.5 RAG retrieval M-08–M-10 | done by Jessie | `results/rag_retrieval.csv`, `results/rag_m10_judge.csv` |
| 3.6 red teaming, two members | done, lighter: one tester (Jessie), 36 attempts; closed for this round | `results/redteam_log.csv`, `results/questionnaires.csv` |
| 3.7 user tests, 3–5 people from outside the group | not done: no outside participants; a member's hands-on trial instead | report section 8, `user_test_kit.md` |
| 3.8 regression rule | done for the judge (prompt v1 → v3, every answer judged again) | `scores/judge_2026-11-15.csv`, `judge_2026-11-15_v1.csv` |

## Part 4 Rubric

| Requirement | Status | Where |
| --- | --- | --- |
| 4.1–4.4 scoring of the chat set and core tasks | done | `scores/chat_scores_2026-11-15.md` |
| 4.6 second rater | not done: dropped for this round (also for Hassan's, Linlin's and Gift's score files) | – |
| 4.6 judge check (20%, ≥ 80% agreement), 10% repeat | done, lighter: checked by Claude (AI); v1 75%, prompt revised to v3, 92%; repeat 7 of 7 the same | `scores/judge_check_ai_2026-11-15.csv`, `judge_prompt.md` |
| 4.5 calibration examples | others (Hassan) | – |
| 4.8 score sheets | done | `scores/` |
| 4.9 team decisions | prepared; the team signs | `team_decisions.md` |

## Part 5 Records, report, sign-off

| Requirement | Status | Where |
| --- | --- | --- |
| 5.1 run log, dialogues, questionnaires, red-team log, eval sets, packages, score sheets, ranking CSV, report | done | `results/`, `scores/`, `reports/` |
| 5.1 observations.csv | header only: no user tests | `results/observations.csv` |
| 5.1 holdout items | done: 8 items on both variants; the item file stays out of git, the results are in git and the items are now used | `holdout.yaml` (local), `reports/2026-11-15-holdout_ai_tests.md`, report section 5 |
| 5.1 evidence (screenshots, logs) | done for the screen checks; images stay out of git (Q12 text) | `evidence/` |
| 5.2 report in the outline | done | `reports/2026-11-15.md`, `reports/2026-11-15_findings.md` |
| 5.3 item 1: minimum-size rule | open: the documents contradict each other (OPEN_ITEMS #88) | `team_decisions.md` |
| 5.3 item 2: Evaluation Plan against the site | done: 42 items checked and decided | `plan_review.md` |
| 5.3 item 3: who tests the chat | open: team decision | `team_decisions.md` |
| 5.4 sign-off | not done: the team signs | `team_decisions.md` |
