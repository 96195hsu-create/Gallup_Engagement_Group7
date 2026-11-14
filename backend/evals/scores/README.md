# backend/evals/scores

Score sheets of Part 4 (Evaluation v5.1, 4.8 and 5.1): the LLM judge's output (`judge_<date>.csv`, written by
`scripts/llm_judge.py`) and the human raters' sheets. Each run's file gets a row here when it is committed.

| file | what it is |
| --- | --- |
| `judge_2026-11-14.csv` | The judge on the 2026-11-14 AI-test run (`scripts/run_evals.py`): R2, R3, R4 and violations for each chat answer of `multi` and `baseline-1`, 10% judged twice (output codes `<variant>:<question>`) |
