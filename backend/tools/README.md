# backend/tools/

Code that computes numbers (Decimal only) and the tools a model may request. Model-callable tools return placeholders, never raw statistics.

| file | what it is |
| --- | --- |
| `stats.py` | Means, distributions, changes, percentiles (SPEC 4.1–4.8) |
| `ranking.py` | Q12 ranking rule (SPEC 4.10); the Business Goal never enters here |
| `levels.py` | Engagement hierarchy level scores (SPEC 4.8) |
| `plan_check.py` | Plan check (SPEC 4.11) |
| `evidence.py` | Review evidence, annual version (SPEC 4.12–4.13) |
| `agenda.py` | Fixes agenda minutes after the output guard |
| `history.py` | Reads the team's confirmed records (SPEC 3.3) |
| `model_tools.py` | Item views with placeholders for the step-screen modes (`RankingView`, SPEC 8.1) |
| `chat_tools.py` | The Orchestrator's 8 data tools + `search_gallup_docs` + `request_handoff` (SPEC 8.2): no `team_id` in any schema, the session team injected, agent.db read-only for one team |
| `sql_tool.py` | `answer_query` for the `sql_sandbox` tool: runs the model's SELECT in `sandbox.py` (`config.SQL_TOOL_PATH`) |
| `sandbox.py` | Text-to-SQL sandbox (SPEC 3.4, 8.3): one team's rows of `agent.db` in memory, SELECT only, 100 rows, 1 s |
| `placeholders.py` | `fill_placeholders`: the only way numbers reach the screen (SPEC 9.3) |
