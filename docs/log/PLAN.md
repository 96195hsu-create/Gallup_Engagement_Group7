# Demo 0 plan

> Kept as the record of the first plan (October 2026). Everything in it, and most of "Not in Demo 0", was built later; some
> choices changed (no LangGraph, MIN_N 4). The final state is in `SPEC_CONFORMANCE.md`.

Source: `spec/tasks/02_DEMO0_BUILD.md` (wins over SPEC), `SPEC.md` v1.3, `AGENTS.md`.
Stack change approved 2026-10-14: Next.js (`frontend/`) + FastAPI (`backend/api/`) + LangGraph chat router (`backend/core/router.py`).
Code paths below are relative to `backend/`.

## Demo 0 builds (task section 3)

| area | scope | phase |
| --- | --- | --- |
| Data | `pipeline/build_app_db.py`: raw CSVs → cleaned, team-level `app.db` | P1 |
| Calculations | item mean, change, rounding, overall, percentile (Synthetic Benchmark), band, Decline, levels, `rank_items`, `is_manager`, `check_plan`, `kpi_evidence` (annual), formats | P2 |
| Workflow | steps 0–5; Set goal, Generate conversation kit, Save kit edits, Organize notes, Save meeting draft, Confirm meeting record, Save review draft, Draft review summary, Confirm review, Keep going, New focus; wrong-step messages 5.3.1 / 5.3.8 | P3 |
| Drafts & records | versioned drafts, never-overwritten records, commitments | P3 |
| Screens | Dashboard, 1 Results, 2 Conversation Kit, 3 After the Meeting, 4 Review, Score record, Decision History (read-only); team switcher; chat on 1–4 | P6 |
| Agents | Orchestrator `classify`; Results Analysis `card_rationales`, `explain_card`; Coach `generate_kit`, `gallup_qa`; Plan & Follow-up `extract_notes`, `review_summary` | P5 |
| Chat intents | `explain_card`, `why_question`, `gallup_qa`, `navigate`, `out_of_scope`; others → OUT_OF_SCOPE; screen requests → SCREEN_REQUEST_UNSUPPORTED | P5 |
| Guards | input guard; output guard rules 1–10 | P4 |
| LLM | GW Azure client; FakeLLM | P4 |
| RAG | `rag/ingest.py` + BM25 over d01–d04; empty folder → `[]` | P5 |
| Logging | `agent_calls`, `ui_events` | P4 |

## Not in Demo 0 (stub or not shown)

Interface Agent and Customizable Views · Action Assistant · `adjust_kit` · `plan_check_text` model call · Change goal Yes/No flow ·
Adjust the plan · Reschedule review · Edit confirmed record · Regenerate · Metrics page · LLM cache · embeddings ·
response distribution · notifications.

## Demo Profile (task section 4; all in `config.py` with `# DEMO PROFILE`, listed in `spec/OPEN_ITEMS.md`)

Data from `data/raw/` v3.4 · surveys 2024/2025/2026-Annual dated by `results_released` · `MIN_N = 5` and its texts ·
`DEMO_TODAY = 2026-10-14` · `DEMO_MANAGER = "Demo Manager"` · team switcher lists all teams ("Demo mode: all teams") ·
dataset team names · four annual KPIs · annual KPI periods, "Next annual update" · Synthetic Benchmark from the
cross-team distribution per survey · past actions from the dataset's decision tables · Q00 from `overall_satisfaction` ·
item n = non-empty answers.

## Phase gates

See `docs/log/PROGRESS.md` for the status of each gate and `docs/log/SPEC_CONFORMANCE.md` for every SPEC section.
