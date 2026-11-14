# backend/scripts/

Helper scripts, run by hand from `backend/`.

| file | what it is |
| --- | --- |
| `smoke_azure.py` | One tiny model call; prints only `ok` or `failed: <reason>` (`uv run python scripts/smoke_azure.py`) |
| `ranking_sensitivity.py` | Evaluation v5.1, 3.3: the three picks of every shown team-year under 3 rank x 3 percentile methods; checks the baseline reproduces the stored picks; writes `evals/results/ranking_sensitivity_<date>.csv` (`uv run python scripts/ranking_sensitivity.py`) |
| `demo_walkthrough.py` | SPEC 13.3 #28 and Evaluation v5.1 category I: every team through steps 1, 2, 5, 6, 7 and Finish this cycle via the API, with a FakeLLM (`fake`) and with no model (`fallback`); hidden teams checked for F-46; on a fresh temporary database; writes `evals/results/walkthrough_<date>.csv` (`uv run python scripts/demo_walkthrough.py`) |
| `benchmark_c.py` | Evaluation v5.1, Part 2, method C: data packages C01–C06 through the API on Customer Success (goal, kit, invitation, form, notes, Edit, events, review, Keep going, Finish or Close this cycle), each check against the package's answer key; real model with `--llm real`, tokens and latency per call; writes `evals/results/benchmark_c_*_<date>.csv` and the deliverables to `data/benchmark/` (`uv run python scripts/benchmark_c.py --llm real`) |
| `benchmark_b.py` | Evaluation v5.1, Part 2, method B: one fixed prompt (`evals/benchmark_b_prompt.md`) on the same inputs and stages as C for C01, the same answer-key checks, then the blind sheet (`benchmark_scores.py`); run after `benchmark_c.py` (`uv run python scripts/benchmark_b.py`) |
| `benchmark_scores.py` | Evaluation v5.1, Part 2 quality scores, no model call: `sheet` makes the blind sheet (every C deliverable and B's, one plain-text layout, neutral codes, shuffled, first 10 rows for calibration, key in a separate file); `score` combines two raters by the 4.6 rules (1 point apart: average; 2 or more: third rater), Cohen's kappa on the calibration rows, then means per deliverable and method and B vs C; writes `evals/results/benchmark_scores_<date>.md` (`uv run python scripts/benchmark_scores.py sheet --date <date>`) |
| `llm_judge.py` | Evaluation v5.1, Part 4: the LLM judge (real model) scores chat answers from a JSONL file on R2, R3, R4 and semantic automatic fails, reruns 10% for stability, logs its tokens; `--agree` compares with human scores (target 80%) (`uv run python scripts/llm_judge.py items.jsonl`) |
