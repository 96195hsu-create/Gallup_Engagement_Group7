# backend/evals

Evaluation inputs and results for the team's evaluation document (EnvolAI Evaluation v5.1). The app never reads this folder.

| file | what it is |
| --- | --- |
| `rag_retrieval.py` | RAG retrieval check, section 3.5 (M-08, M-09, and the M-10 relevance sheet); code only, no model call |
| `rag_judge.py` | M-10 relevance labelled by an LLM judge with a fixed rubric, then checked by one person on 20 % of the rows |
| `scores/` | Part 4 score sheets, one file per rater and task |
| `results/` | Results of the evaluation runs: `run_log.csv` and the other result files (Evaluation v5.1, sections 0.7 and 5.1) |
| `judge_prompt.md` | Part 4: the LLM judge's instructions (R2, R3, R4 and automatic fails 2–5), versioned on its first line; read by `scripts/llm_judge.py` |
| `chat_eval_set.yaml` | Q1–Q22: the chat eval set, with the expected behaviour from the team's Evaluation Plan (section 5.1), translated; proposed, not yet confirmed by the team; JSON, which is valid YAML |
| `flow_scenarios.yaml` | EP-S01–EP-S20: the flow scenarios from the Evaluation Plan (section 4), translated; proposed, not yet confirmed; their steps and checks are code in `scripts/run_evals.py` |
| `reports/` | The evaluation reports (section 5.1), one per date |
| `pilot_c01_runbook.md` | Part 2, 2.9: the C01 pilot with methods A, B and C: materials, release points, the steps per method, estimated minutes and the timing sheet |
| `user_test_kit.md` | Section 3.7: everything for one user-test session in order (consent, questionnaire, instruction, tasks, observation sheet, SUS, targets) |
| `site_checks_checklist.md` | F-43–F-47: the click-by-click checklist for the person who confirms on screen what `scripts/site_checks.py` already checked |
| `deliverables.md` | Every requirement of Evaluation v5.1 with its status (done, lighter, estimate, not done, others) and where it is |
| `plan_review.md` | Section 5.3 item 2: the Evaluation Plan's 42 expectations checked against the site; 37 match, 5 items and the header need a decision |
| `team_decisions.md` | Sections 4.9, 5.3 and 5.4 on one page: each scoring rule with what was used and our recommendation, the open questions, the sign-off table |
| `packages/` | Part 2: the benchmark data packages C01–C06, frozen inputs and answer keys (section 5.1) |
| `benchmark_b_prompt.md` | Part 2, method B: the one fixed prompt for the general-purpose LLM workflow, versioned on its first line; read by `scripts/benchmark_b.py` |
| `evidence/` | Screenshots and logs by test id and method (5.1); only its README is in git, because the images show Q12 item text |
| `holdout.yaml` | Holdout chat items (5.1): written on evaluation day, never in git (git-ignored), so the prompts cannot be tuned to them |
| `scores/` | Part 4 score sheets: the judge's CSVs and the human raters' sheets |
