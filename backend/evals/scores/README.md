# backend/evals/scores

Score sheets of Part 4 (Evaluation v5.1, 4.8 and 5.1): the LLM judge's output (`judge_<date>.csv`, written by
`scripts/llm_judge.py`) and the human raters' sheets. Each run's file gets a row here when it is committed.

| file | what it is |
| --- | --- |
| `judge_2026-11-14.csv` | The judge on the 2026-11-14 AI-test run (`scripts/run_evals.py`): R2, R3, R4 and violations for each chat answer of `multi` and `baseline-1`, 10% judged twice (output codes `<variant>:<question>`) |
| `judge_2026-11-15.csv` | The judge (prompt v2) on the 2026-11-15 run: R2–R4 and violations per chat answer, both variants, stability reruns (`:r2`–`:r4`) and a 10% repeat |
| `judge_2026-11-15_v1.csv` | The same answers judged with prompt v1, kept for comparison; v2 followed the check of the judge (75% agreement) |
| `chat_scores_2026-11-15.md` | **The chat score sheet**: every answer of both variants with R1–R5, the score /10, the verdict (Correct / Correct refusal / Wrong) and every reason; ⚑ marks judge-only verdicts for the human check |
| `chat_scores_2026-11-15.csv` | The same per answer, for sorting |
| `reviewer_notes.json` | Our notes for the human check of the judge; they never change a score |
| `judge_check_ai_2026-11-15.csv` | The check of the judge (4.6) on 10 answers, done by Claude (AI) instead of a person on JC's instruction (2026-11-15): its R2–R4 next to the judge's, with the reason; `scripts/score_sheets.py build` uses its scores on these items |
| `benchmark_quality_ai_2026-11-14.csv` | Part 2 quality 1–5 on the 28 deliverables of the blind sheet, scored by Claude (AI), one rater, not blind (JC's instruction, 2026-11-15): six criteria, mean and reason per deliverable, with the method |
| `judge_2026-11-15-holdout.csv`, `chat_scores_2026-11-15-holdout.md`, `chat_scores_2026-11-15-holdout.csv` | The holdout run (5.1): the judge (v3) and the score sheet, the same rules as the eval set |
