# backend/core/

The app's own logic: what step a cycle is in, who may change it, and how agents get called. Agents never touch the database; code here does.

| file | what it is |
| --- | --- |
| `feedback.py` | The manager's thumbs up or down on a chat answer or an AI draft (`feedback` table): the note is input-checked and stored with names replaced; changes no draft, record or step |
| `state_machine.py` | SPEC 5 workflow: the only place that changes `cycles.step` |
| `notes_file.py` | Meeting notes from an uploaded .txt, .docx or .pdf (task 03 A4); saves nothing |
| `view_prefs.py` | Survey overview Favorite view per team (`team_view_prefs`); changes only on the manager's Save / Reset |
| `team_members.py` | Team member list per team (`team_members`): the manager first, "Edit team list"; `replace_names` puts "Team member" in their place before any text goes to a model (task 03 A9, task 04) |
| `chat_service.py` | Chat endpoint wiring (Orchestrator handoff, task 04): reads the context, builds the tools on the session team's agent.db rows, runs `agents/orchestrator.chat`, writes `chat_turns` and `agent_calls`; host adapters in `_host_*` |
| `usage.py` | Chat usage limits (15 per manager per hour, 60 per team per day [TBC]); counts only messages sent to the model |
| `dispatch.py` | Builds agent inputs from the database and writes their drafts |
| `agent_runner.py` | Calls one agent mode, validates it, retries once, falls back, logs `agent_calls` |
| `results.py` | Team results for one survey: item stats, overall, levels, decline flags |
| `records.py` | Drafts and records (SPEC 3.2) |
| `team_input.py` | Optional steps 3 Invite the team and 4 Gather input (SPEC 15.2), simulated: free/busy, invitation, replies, the team's anonymous form, themes, questions added to the kit |
| `db.py` | SQLite connection and short write transactions |
| `messages.py` | Every fixed chat reply, notice and error (SPEC 6.3), word for word |
| `clock.py` | Business dates (`today()`); the demo date lives here |
| `cycle_names.py` | A cycle's name: the manager's, or one built from its start month and focus items or goal |
