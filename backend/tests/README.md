# backend/tests/

pytest suite (`uv run pytest -q`). Never calls the model; tests that need `data/raw/` skip when it is missing.

| file | what it is |
| --- | --- |
| `conftest.py` | Shared fixtures: built database, fresh copy per test, FakeLLM, no-key mode |
| `test_tools_spec13.py` | SPEC 13 acceptance tests 1–6 and 11 |
| `test_tools_more.py` | SPEC 13 tests 12, 13, 16 and Q12 evidence |
| `test_state_machine.py` | SPEC 13 test 8: allowed and refused steps |
| `test_guards.py` | SPEC 13 tests 10 and 14 |
| `test_agent_modes.py` | Valid output accepted; bad output → retry → fallback; all logged |
| `test_api_flow.py` | API flow: set goal, MIN_N (3 hidden, 4 shown), health, chat incl. screen requests |
| `test_view_prefs.py` | Favourite view per team in `team_view_prefs`: save, reset, refused codes, per team (task 03 A5) |
| `test_notifications.py` | The only notification sender sends nothing (task 03 A8) |
| `test_notes_file.py` | Notes upload: .txt, .docx, .pdf, refused types and sizes; nothing saved (task 03 A4) |
| `test_concurrency.py` | Regression: database locks and duplicate active cycles |
| `test_data_build.py` | `data/app.db` builds with team-level data only |
| `test_cleaning.py` | Cleaned layer checks and stop rules |
| `test_privacy_and_secrets.py` | Q12 wording, no key or endpoint in tracked files, no row-level data |
| `test_readmes.py` | Every folder has a README that names each of its files (AGENTS.md "Repository layout") |
| `fixtures/` | Small hand-made inputs for tests |
