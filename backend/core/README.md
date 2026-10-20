# backend/core/

The app's own logic: what step a cycle is in, who may change it, and how agents get called. Agents never touch the database; code here does.

| file | what it is |
| --- | --- |
| `state_machine.py` | SPEC 5 workflow: the only place that changes `cycles.step` |
| `notes_file.py` | Meeting notes from an uploaded .txt, .docx or .pdf (task 03 A4); saves nothing |
| `view_prefs.py` | Survey overview Favourite view per team (`team_view_prefs`); changes only on the manager's Save / Reset |
| `router.py` | Chat flow (SPEC 6.1) as a LangGraph graph: input guard → classify → validate → handler |
| `dispatch.py` | Builds agent inputs from the database and writes their drafts |
| `agent_runner.py` | Calls one agent mode, validates it, retries once, falls back, logs `agent_calls` |
| `results.py` | Team results for one survey: item stats, overall, levels, decline flags |
| `records.py` | Drafts and records (SPEC 3.2) |
| `db.py` | SQLite connection and short write transactions |
| `messages.py` | Every fixed chat reply, notice and error (SPEC 6.3), word for word |
| `clock.py` | Business dates (`today()`); the demo date lives here |
