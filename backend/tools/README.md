# backend/tools/

Code that computes numbers (Decimal only) and the tools a model may request. Model-callable tools return placeholders, never raw statistics.

| file | what it is |
| --- | --- |
| `stats.py` | Means, distributions, changes, percentiles (SPEC 4.1–4.8) and `kpi_change` (the displayed KPI change and its verdict) |
| `ranking.py` | Q12 ranking rule (SPEC 4.10); the Business Goal never enters here |
| `levels.py` | Engagement hierarchy level scores (SPEC 4.8) |
| `product_kpis.py` | Product success measures (SPEC 4 item 14) for the Metrics page: conversation, shared ownership and review completion rates |
| `ai_monitor.py` | Live AI monitoring for the Metrics page (OPEN_ITEMS #110): answered, stopped, failed, slow, ratings and alerts from `agent_calls`; counts only |
| `ai_reliance.py` | What became of each AI suggestion (kept, edited, removed) against the confirmed records (OPEN_ITEMS #110); counts only |
| `plan_check.py` | Plan check (SPEC 4.11): owners are team member ids; code sets `owner_is_manager` from the member list |
| `evidence.py` | Review evidence (SPEC 4.12–4.13): KPI years, Q12 evidence, and `model_view` (status and direction only, for `review_summary`) |
| `reminders.py` | Reminder previews (SPEC 4.15): owner 7 days / 1 day before and overdue, Monday summary; regenerated on every change, never sent |
| `agenda.py` | Fixes agenda minutes after the output guard |
| `history.py` | Reads the team's confirmed records (SPEC 3.3) |
| `model_tools.py` | Item views with placeholders for the step-screen modes (`RankingView`, SPEC 8.1) |
| `chat_tools.py` | The Orchestrator's 8 data tools + `search_gallup_docs` + `request_handoff` (SPEC 8.2): no `team_id` in any schema, the session team injected, agent.db read-only for one team |
| `sql_tool.py` | `answer_query` for the `sql_sandbox` tool: runs the model's SELECT in `sandbox.py` (`config.SQL_TOOL_PATH`) |
| `sandbox.py` | Text-to-SQL sandbox (SPEC 3.4, 8.3): one team's rows of `agent.db` in memory, SELECT only, 100 rows, 1 s |
| `placeholders.py` | `fill_placeholders`: the only way numbers reach the screen (SPEC 9.3) |
