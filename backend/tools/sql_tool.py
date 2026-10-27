"""`answer_query` for the Orchestrator's `sql_sandbox` tool (task 04 section 5, SPEC 8.3).

The Orchestrator handoff calls the data package's `5_app_integration/sql_tool.py` by file path. That module only knows
the package's table names (`business_kpis`, `card_role`, ...), while this app's `agent.db` uses the SPEC 3.4 names
(`kpis`, `picked_this_cycle`, ...). This module has the same call shape and runs the query in `tools/sandbox.py`
(one team, SELECT only, one statement, 100 rows, 1 s, years below MIN_N removed). `config.SQL_TOOL_PATH` points here.

There is no `check_answer`: every number of a sandbox result is already recorded for the chat output check
(`tools/chat_tools.py`, `guard/chat_output.py`), which also blocks causal wording (spec/OPEN_ITEMS.md #48).
"""

from __future__ import annotations

from pathlib import Path

from tools.sandbox import SandboxError, run_sql


def answer_query(agent_db_path: str, team_id: str, sql: str, as_of_date: str | None = None) -> dict:
    """{"columns", "rows"} or {"error"}. `as_of_date` is accepted for the call shape; agent.db holds released years only."""
    try:
        return run_sql(team_id, sql, Path(agent_db_path))
    except SandboxError as e:
        return {"error": str(e)}
