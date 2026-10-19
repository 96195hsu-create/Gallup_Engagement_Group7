# data/

Local data only. Everything here except this README is git-ignored: the dataset is row-level, and `app.db` is rebuilt from it.

| file | what it is |
| --- | --- |
| `raw/` | Dataset v3.4, unzipped (you add it; README Setup step 1). Read only by `backend/pipeline/`. Never use `raw/dev/` |
| `cleaned/` | Cleaned layer made by `backend/pipeline/run_all.py` (CSVs, cleaning log, cleaned and agent databases) |
| `app.db` | The app's database (team-level counts, cycles, drafts, records), made by `backend/pipeline/build_app_db.py` |
