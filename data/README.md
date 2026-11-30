# data/

Local data only. Everything here except this README is git-ignored: the dataset is row-level, and `app.db` and `agent.db` are rebuilt from it.

| file | what it is |
| --- | --- |
| `raw/` | Dataset v3.5 (you add it; README Setup step 1): `data/`, `schema/`, the package `README.md` and `HANDBOOK.md`, and `package/` (its pipeline, databases and `5_app_integration/`, for Part B and task 04). Read only by `backend/pipeline/`. Never use `raw/dev/` |
| `cleaned/` | Cleaned layer made by `backend/pipeline/run_all.py` (CSVs, cleaning log, cleaned and agent databases) |
| `evals/` | AI-test answers (questions, answers, tool results and Gallup passages) saved by `backend/scripts/run_evals.py` for the people who check the judge |
| `benchmark/` | Evaluation Part 2 deliverables (C and B outputs, with Q12 item text and Gallup quotes), the blind scoring sheet and its code key, made by `backend/scripts/benchmark_c.py` and `benchmark_b.py` |
| `app.db` | The app's database (team-level counts, cycles, drafts, records), made by `backend/pipeline/build_app_db.py` |
| `session_secret` | The key that signs sign-in cookies, made once by `backend/config.py` so a restart signs no one out. Never share it |
| `agent.db` | Read-only database for the agents' tools (SPEC 3.4), made from `app.db` by `backend/pipeline/build_agent_db.py` |
| `demo/` | The presentation copy (`app.db`, `agent.db`) made by `backend/scripts/build_demo_db.py`; the backend uses it when started with `DB_DIR=data/demo` |
