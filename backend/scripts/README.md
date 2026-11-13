# backend/scripts/

Helper scripts, run by hand from `backend/`.

| file | what it is |
| --- | --- |
| `smoke_azure.py` | One tiny model call; prints only `ok` or `failed: <reason>` (`uv run python scripts/smoke_azure.py`) |
| `ranking_sensitivity.py` | Evaluation v5.1, 3.3: the three picks of every shown team-year under 3 rank x 3 percentile methods; checks the baseline reproduces the stored picks; writes `evals/results/ranking_sensitivity_<date>.csv` (`uv run python scripts/ranking_sensitivity.py`) |
| `demo_walkthrough.py` | SPEC 13.3 #28 and Evaluation v5.1 category I: every team through steps 1, 2, 5, 6, 7 and Finish this cycle via the API, with a FakeLLM (`fake`) and with no model (`fallback`); hidden teams checked for F-46; on a fresh temporary database; writes `evals/results/walkthrough_<date>.csv` (`uv run python scripts/demo_walkthrough.py`) |
| `llm_judge.py` | Evaluation v5.1, Part 4: the LLM judge (real model) scores chat answers from a JSONL file on R2, R3, R4 and semantic automatic fails, reruns 10% for stability, logs its tokens; `--agree` compares with human scores (target 80%) (`uv run python scripts/llm_judge.py items.jsonl`) |
