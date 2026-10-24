# backend/core/

The app's own logic: what step a cycle is in, who may change it, and how agents get called. Agents never touch the database; code here does.

| file | what it is |
| --- | --- |
| `state_machine.py` | SPEC 5 workflow: the only place that changes `cycles.step` |
| `notes_file.py` | Meeting notes from an uploaded .txt, .docx or .pdf (task 03 A4); saves nothing |
| `view_prefs.py` | Survey overview Favorite view per team (`team_view_prefs`); changes only on the manager's Save / Reset |
| `team_members.py` | Team member list per team (`team_members`): the manager first, "Edit team list"; `replace_names` puts "Team member" in their place before any text goes to a model (task 03 A9, task 04) |
| `router.py` | Chat flow (SPEC v1.7 6.1, task 04) as a LangGraph graph: usage limit → input check → names replaced → Orchestrator `chat` with tools → output check (one rewrite) |
| `usage.py` | `check_usage`: chat limits per manager per hour and per team per day [TBC] |
| `dispatch.py` | Builds agent inputs from the database and writes their drafts |
| `agent_runner.py` | Calls one agent mode, validates it, retries once, falls back, logs `agent_calls` |
| `results.py` | Team results for one survey: item stats, overall, levels, decline flags |
| `records.py` | Drafts and records (SPEC 3.2) |
| `db.py` | SQLite connection and short write transactions |
| `messages.py` | Every fixed chat reply, notice and error (SPEC 6.3), word for word |
| `clock.py` | Business dates (`today()`); the demo date lives here |
