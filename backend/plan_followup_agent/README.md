# backend/plan_followup_agent/

Entry points of the Plan & Follow-up handoff, kept so the teammate's own scripts still run. The app itself calls
`agents/plan_followup.py` through `core/dispatch.py`.

| file | what it is |
| --- | --- |
| `demo.py` | Offline plan-check demo: `uv run python -m plan_followup_agent.demo` (no model, no database) |
