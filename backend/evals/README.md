# backend/evals

Evaluation inputs and results for the team's evaluation document (EnvolAI Evaluation v5.1). The app never reads this folder.

| file | what it is |
| --- | --- |
| `results/` | Results of the evaluation runs: `run_log.csv` and the other result files (Evaluation v5.1, sections 0.7 and 5.1) |
| `judge_prompt.md` | Part 4: the LLM judge's instructions (R2, R3, R4 and automatic fails 2–5), versioned on its first line; read by `scripts/llm_judge.py` |
| `chat_eval_set.yaml` | Q1–Q22: the chat eval set, with the expected behaviour from the team's Evaluation Plan (section 5.1), translated; proposed, not yet confirmed by the team; JSON, which is valid YAML |
| `flow_scenarios.yaml` | EP-S01–EP-S20: the flow scenarios from the Evaluation Plan (section 4), translated; proposed, not yet confirmed; their steps and checks are code in `scripts/run_evals.py` |
| `reports/` | The evaluation reports (section 5.1), one per date |
| `packages/` | Part 2: the benchmark data packages C01–C06, frozen inputs and answer keys (section 5.1) |
| `benchmark_b_prompt.md` | Part 2, method B: the one fixed prompt for the general-purpose LLM workflow, versioned on its first line; read by `scripts/benchmark_b.py` |
| `scores/` | Part 4 score sheets: the judge's CSVs and the human raters' sheets |
