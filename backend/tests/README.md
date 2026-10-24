# backend/tests/

pytest suite (`uv run pytest -q`). Never calls the model; tests that need `data/raw/` skip when it is missing.

| file | what it is |
| --- | --- |
| `conftest.py` | Shared fixtures: built database, fresh copy per test, FakeLLM, no-key mode |
| `test_tools_spec13.py` | SPEC 13 acceptance tests 1–6 and 11 |
| `test_tools_more.py` | SPEC 13 tests 12, 13 (chat tool schemas and team injection), 16 and Q12 evidence |
| `test_state_machine.py` | SPEC 13 test 8: allowed and refused steps |
| `test_guards.py` | SPEC 13 tests 10 and 14 |
| `test_agent_modes.py` | Valid output accepted; bad output → retry → fallback; all logged |
| `test_api_flow.py` | API flow: set goal, MIN_N (3 hidden, 4 shown), health, chat with the offline demo model |
| `test_view_prefs.py` | Favorite view per team in `team_view_prefs`: save, reset, refused codes, per team (task 03 A5) |
| `test_messages.py` | The text catalog is SPEC v1.7 6.4 word for word; removed v1.5 keys are gone (task 03 A3) |
| `test_team_members.py` | Team member list: starts with the manager, edit, never deleted, names not logged (task 03 A9) |
| `test_dataset_13_2.py` | SPEC 13.2 dataset tests for Support Center - Evening; the ranking test is xfail per OPEN_ITEMS #30 |
| `test_notifications.py` | The only notification sender sends nothing (task 03 A8) |
| `test_notes_file.py` | Notes upload: .txt, .docx, .pdf, refused types and sizes; nothing saved (task 03 A4) |
| `test_concurrency.py` | Regression: database locks and duplicate active cycles |
| `test_data_build.py` | `data/app.db` builds with team-level data only |
| `test_databases.py` | Task 03 B1: the SPEC 3.1 tables of `app.db`, SPEC 13 tests 16 (Synthetic Benchmark) and 17 (`agent.db`) |
| `test_cleaning.py` | Cleaned layer checks and stop rules |
| `test_privacy_and_secrets.py` | Q12 wording, no key or endpoint in tracked files, no row-level data |
| `test_readmes.py` | Every folder has a README that names each of its files (AGENTS.md "Repository layout") |
| `test_chat_sandbox.py` | Task 04: Text-to-SQL sandbox rules (SELECT only, known tables, 100 rows, 1 s, small years removed, no owners) |
| `test_chat_tools.py` | Task 04: each chat tool, `calculate` inputs, SQL fixed once, hand-offs, name replacement |
| `test_chat_check.py` | Task 04: chat output check (numbers at displayed rounding, refused content) |
| `test_chat_flow.py` | Task 04 section 9: chat flow with FakeLLM (routing, team id, 3-call cap, names, rewrite, fixed messages, "Go to") |
| `fixtures/` | Small hand-made inputs for tests |
