# backend/scripts/

Helper scripts, run by hand from `backend/`.

| file | what it is |
| --- | --- |
| `smoke_azure.py` | One tiny model call; prints only `ok` or `failed: <reason>` (`uv run python scripts/smoke_azure.py`) |
| `ranking_sensitivity.py` | Evaluation v5.1, 3.3: the three picks of every shown team-year under 3 rank x 3 percentile methods; checks the baseline reproduces the stored picks; writes `evals/results/ranking_sensitivity_<date>.csv` (`uv run python scripts/ranking_sensitivity.py`) |
