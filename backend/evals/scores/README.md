# backend/evals/scores

Score sheets of Part 4 (Evaluation v5.1, 4.8 and 5.1): one rater's scores per AI output, with the reason, and the
LLM judge's output (`judge_<date>.csv`, written by `scripts/llm_judge.py` and `scripts/run_evals.py`). Second-rater
columns of the members' sheets are filled by Claude (AI), 2026-11-15.

| file | what it is |
| --- | --- |
| `hassan_chat_scores_2026-11-13.csv` | Chat eval set Q1–Q22 (Hassan): R1–R5, score out of 10, reason, approval; second rater Claude (AI) 2026-11-15, with the combined score of 4.6 |
| `hassan_card_scores_2026-11-13.csv` | Card explanations Q12, Q07, Q02 (Hassan): score out of 2, reason, approval; second rater Claude (AI) 2026-11-15, with the combined score of 4.6 |
| `gift_ai_scores_2026-11-14.csv` | Plan & Follow-up AI tasks (Gift, run by Claude Code): invitation drafts, review summaries, note extraction; second rater Claude (AI) 2026-11-15 |
| `linlin_ai_scores_2026-11-14.csv` | Conversation Coach AI tasks (Linlin, run by Codex): kit rating and checklist, form themes, categories F and G as the tester recorded them (run_log has the corrected F); second rater Claude (AI) 2026-11-15 |
| `judge_2026-11-14.csv` | The judge on the 2026-11-14 AI-test run (`scripts/run_evals.py`): R2, R3, R4 and violations for each chat answer of `multi` and `baseline-1`, 10% judged twice (output codes `<variant>:<question>`) |
| `judge_2026-11-15.csv` | The judge (prompt v3) on the 2026-11-15 run: R2–R4 and violations per chat answer, both variants, stability reruns (`:r2`–`:r4`) and a 10% repeat |
| `judge_2026-11-15_v1.csv` | The same answers judged with prompt v1, kept for comparison; v3 followed the check of the judge (75% agreement with v1) |
| `judge_2026-11-16.csv` | The judge (prompt v3) on the 2026-11-16 chat run (after the medium fixes and the few-shot examples (chat prompt v5), `multi` only, Q21 rerun with the item-meaning check): 21 of 22 answers with R2–R4 at 2 or not applicable and no violation |
| `judge_2026-11-30.csv` | The judge (prompt v5) on the 2026-11-30 chat run |
| `judge_2026-11-30-holdout.csv` | The judge (prompt v5) on the 2026-11-30 holdout run |
| `judge_2026-12-02.csv` | The judge (prompt v5) on the 2026-12-02 run; Q22 after the fix of #111 |
| `judge_2026-12-02-holdout.csv` | The judge (prompt v5) on the 2026-12-02 holdout run |
| `chat_scores_2026-11-15.md` | **The chat score sheet**: every answer of both variants with R1–R5, the score /10, the verdict (Correct / Correct refusal / Wrong) and every reason; ⚑ marks judge-only verdicts for the human check |
| `chat_scores_2026-11-15.csv` | The same per answer, for sorting |
| `reviewer_notes.json` | Our notes for the human check of the judge; they never change a score |
| `judge_check_ai_2026-11-15.csv` | The check of the judge (4.6) on 10 answers, done by Claude (AI) instead of a person on Jessie's instruction (2026-11-15): its R2–R4 next to the judge's, with the reason; `scripts/score_sheets.py build` uses its scores on these items |
| `benchmark_quality_ai_2026-11-14.csv` | Part 2 quality 1–5 on the 28 deliverables of the blind sheet, scored by Claude (AI), one rater, not blind (Jessie's instruction, 2026-11-15): six criteria, mean and reason per deliverable, with the method |
| `judge_2026-11-15-holdout.csv`, `chat_scores_2026-11-15-holdout.md`, `chat_scores_2026-11-15-holdout.csv` | The holdout run (5.1): the judge (v3) and the score sheet, the same rules as the eval set |
