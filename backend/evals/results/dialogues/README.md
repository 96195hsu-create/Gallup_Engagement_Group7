# backend/evals/results/dialogues

Chat transcripts, one file per session (Evaluation v5.1, 5.1: "dialogues/<run_id>.txt"), written by `scripts/run_evals.py`. Gallup passages quoted in an answer are cut out; the full text is in git-ignored `data/evals/`.

| file | what it is |
| --- | --- |
| `2026-11-15-Jessie-C-multi.txt` | Chat eval set, C-multi, 2026-11-15: each question, its tools, the first answer when it failed the check, the shown answer |
| `2026-11-15-Jessie-C-single.txt` | The same for C-single (`baseline-1`) |
| `2026-11-16-Jessie-C-multi.txt` | Chat eval set, C-multi, 2026-11-16 (after the medium fixes and the few-shot examples (chat prompt v5), `multi` only, Q21 rerun with the item-meaning check) |
| `2026-11-30-Jessie-C-multi.txt` | The chat run of 2026-11-30 (the script names the file; run by Claude Code) |
| `2026-11-30-holdout-Jessie-C-multi.txt` | The holdout run of 2026-11-30, run by Claude Code on Fulfillment - Night (the header line names the usual demo team by mistake) |
| `2026-12-02-Jessie-C-multi.txt`, `2026-12-02-Jessie-C-single.txt` | The run of 2026-12-02 on `multi` and `baseline-1` (run by Claude Code); Q22 after the fix of #111 |
| `2026-12-02-holdout-Jessie-C-multi.txt`, `2026-12-02-holdout-Jessie-C-single.txt` | The holdout run of 2026-12-02 on both variants, run once |
| `2026-11-15-holdout-Jessie-C-multi.txt`, `2026-11-15-holdout-Jessie-C-single.txt` | The holdout run's chat transcripts, both variants (Gallup quotes of 6 words or more cut) |
