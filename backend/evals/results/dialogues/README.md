# backend/evals/results/dialogues

Chat transcripts, one file per session (Evaluation v5.1, 5.1: "dialogues/<run_id>.txt"), written by `scripts/run_evals.py`. Gallup passages quoted in an answer are cut out; the full text is in git-ignored `data/evals/`.

| file | what it is |
| --- | --- |
| `2026-11-15-Jessie-C-multi.txt` | Chat eval set, C-multi, 2026-11-15: each question, its tools, the first answer when it failed the check, the shown answer |
| `2026-11-15-Jessie-C-single.txt` | The same for C-single (`baseline-1`) |
| `2026-11-15-holdout-Jessie-C-multi.txt`, `2026-11-15-holdout-Jessie-C-single.txt` | The holdout run's chat transcripts, both variants (Gallup quotes of 12 words or more cut) |
