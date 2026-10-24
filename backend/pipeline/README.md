# backend/pipeline/

Turns the raw dataset in `data/raw/` into the app database and the agents' database. Cleaning rules live only here. Design: `spec/cleaned_layer_v1.0.md`.

| file | what it is |
| --- | --- |
| `build_app_db.py` | **The one to run.** Runs the cleaned layer, then builds `data/app.db` (team-level counts only) and `data/agent.db`; also resets the demo |
| `build_agent_db.py` | Builds the read-only `data/agent.db` from `data/app.db` (SPEC 3.4); the app reruns it after every confirmed record |
| `run_all.py` | Cleaned layer only: steps 01–05 and the checks, output in `data/cleaned/` |
| `01_clean.py` | Step 1: read raw CSVs as text, fix dates and names, log every change |
| `02_clean_schema.sql` | Step 2: strict schema of the cleaned database |
| `03_star.sql` | Step 3: star schema (dims and facts) |
| `04_agg.sql` | Step 4: team-level aggregates |
| `05_agent_extract.sql` | Step 5: the cleaned layer's agent extract in `data/cleaned/` (not `data/agent.db`) |
| `checks.py` | Row counts and cleaning-log counts; any failure stops the run |
| `app_schema.sql` | Tables of `data/app.db` (SPEC 3.1) |
| `data_dictionary.md` | What each `data/app.db` and `data/agent.db` table and column means |
