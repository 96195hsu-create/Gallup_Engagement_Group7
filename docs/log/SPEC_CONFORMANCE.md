# SPEC conformance

Every requirement in the SPEC and `AGENTS.md`, mapped to the code and the test that proves it. Started 2026-10-14; statuses
checked again for the final submission on 2026-12-11 (745 tests pass).

Legend: ✅ built and tested · 🟡 partly built (what is missing is stated) ·
➖ dropped or not needed · 🔀 approved deviation (see `spec/OPEN_ITEMS.md`)

Code paths are relative to `backend/` (frontend and spec paths start with `frontend/` and `spec/`).

## Approved deviations

| # | SPEC / task says | we do | approved by |
| --- | --- | --- | --- |
| D1 | Streamlit UI in `app/`, plain Python, no framework (SPEC 10, 12, 14) | Next.js in `frontend/`, FastAPI in `api/`, chat in `core/chat_service.py` + `agents/orchestrator.py` (LangGraph removed 2026-10-26) | team 2026-10-14 |
| D2 | Key never in `.env` (task 02 §5) | changed back 2026-10-22: the key is only in the environment variable (AGENTS rule 12) | team |
| D3 | `reasoning={"effort": "minimal"}` (instructor guide) | `low`; `gpt-5.4` rejects `minimal` (OPEN_ITEMS #4) | team 2026-10-27 (live-tested) |
| D4 | Chat deployment `gpt-5.4-mini` (task default, `# TBD`) | `gpt-5.4` while judging quality | team 2026-10-14 |
| D5 | Q12 texts stored in `config.py` (task 02 §4.2) | texts stay in `data/raw/` → `app.db`; never in source (public repo) | team 2026-10-14 |
| D6 | Fixed messages only from SPEC 6.3 | one extra message, `NOT_BUILT`, kept for `use_new_survey`, which no button calls | to confirm |

## SPEC 0–2: conventions and constants

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 0 | English UI, prompts, labels, comments | all | ✅ | review |
| 2.1 | Q00–Q12 verbatim; Q05/Q09 per Gallup PDF; Q00 "company" | `pipeline/build_app_db.py` → `q12_items` | ✅ 🔀D5 | `test_q12_wording_follows_gallup_pdf` |
| 2.1 | levels, manager-driven, foundational Q01–Q06 | `config.py` | ✅ | `test_1_ranking`, `test_3_levels` |
| 2.2 | business KPIs | `config.KPIS` (Demo Profile: 4 annual) | ✅ | `test_12_kpi_evidence_annual` |
| 2.3 | `today()` from `DEMO_TODAY` in demo mode | `core/clock.py` | ✅ | `test_demo_date_only_moves_forward` |
| 2.3 | sidebar demo date, forward only | `frontend/components/TopBar.tsx` (account menu), `POST /api/demo/today` | ✅ | same |
| 2.3 | current / previous survey | `core/results.py` | ✅ | `test_set_goal_*` |
| 2.4 | settings in `config.py`, TBD marked | `config.py` | ✅ | review |
| 2.4 | `LLM_TEMPERATURE` | defined, not sent to GPT-5 (task §5) | ✅ | — |
| 2.5 | 2 dp, U+2212 minus, "0.00", ordinal percentile + band, ISO dates, KPI formats | `tools/stats.py` | ✅ | `test_2_decline`, `test_5_percentile_format`, `test_4_overall` |
| 2.5 | `PLAN.manager_share` "67%" | the share is computed (`tools/plan_check.py`) and drives the plan check; the placeholder is not shown as text | 🟡 | `test_plan_tools.py` |

## SPEC 3: data

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 3.1 | no individual rows; team-level counts | `pipeline/app_schema.sql`, `build_app_db.py` | ✅ | `test_counts_and_privacy`, `test_app_db_has_no_row_level_data` |
| 3.1 | all tables of v1.7 (incl. `team_members`, `benchmarks`, `business_years`, `earlier_actions`, `carryovers`, `reminders`, `invites`, `input_forms`; v1.7 `cycles` / `commitments`) | `pipeline/app_schema.sql`, `build_app_db.py` (task 03 B1; differences in OPEN_ITEMS #46) | ✅ | `test_app_db_has_the_spec_3_1_tables`, `test_cycles_and_commitments_have_the_v1_7_shape` |
| 3.4 | read-only `agent.db`: team level, reportable years only, names replaced, no counts / owners / drafts; rebuilt after a confirmed record | `pipeline/build_agent_db.py` | ✅ (MIN_N on respondents, #30) | `test_17_agent_db`, `test_agent_db_numbers_match_the_app`, `test_agent_db_is_read_only`, `test_agent_db_rebuilt_after_a_confirmed_record` |
| 3.1 | cycle created at step 0 when a team is first opened | `core/state_machine.active_cycle` | ✅ | `test_navigation_never_changes_step` |
| 3.1 | other teams' confirmed history (`data/generate.py`) | Demo Profile: dataset decisions in `earlier_actions` | 🔀 task 02 | — |
| 3.2 | drafts versioned, `needs_review` | `core/records.py`, `core/state_machine.py` | ✅ | `test_card_rationales_*`, `test_strict_flow.py` |
| 3.2 | records never overwritten, frozen values | `core/records.py`, `core/state_machine.py` `_new_record` | ✅ | `test_confirming_an_edit_reconciles_commitments_and_keeps_history`, `test_edit_review_keeps_the_record_until_the_new_version_is_confirmed` |
| 3.3 | `read_decision_history`, `[number]` masking | `tools/history.py` | ✅ | `test_confirmed_review_and_history_return_saved_answers` |
| task §4.2 | `data/data_dictionary.md` | `data/data_dictionary.md` | ✅ | — |
| cleaned layer v1.0 | raw → cleaned → star/agg → agent DB with checks; app.db built from it | `pipeline/`, `pipeline/build_app_db.py` | ✅ | `test_cleaning.py` |

## SPEC 4: computation (code only, Decimal)

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 4.1–4.4 | item mean, change, display rounding, overall | `tools/stats.py` | ✅ | `test_2_decline`, `test_4_overall` |
| 4.5–4.6 | percentile interpolation, clamp 1–99, bands | `tools/stats.py` | ✅ | `test_5_percentile_format` |
| 4.5 | Synthetic Benchmark curves (Demo Profile: cross-team, per survey) | `build_app_db.py` | ✅ | build |
| 4.7 | Decline on displayed change, never Q00 | `tools/stats.is_decline`, `core/results.py` | ✅ | `test_2_decline` |
| 4.8 | level scores, lowest-percentile item | `tools/levels.py` | ✅ | `test_3_levels` |
| 4.9 | results survey; MIN_N hides everything, no agent call | `api/views.results_survey`, `core/results.py`, `core/dispatch.py` | ✅ | `test_7_min_n` (3 and 4 respondents) |
| 4.10 | ranking, average ranks, tie-breaks, `Pick`, excluded | `tools/ranking.py` | ✅ | `test_1_*`, `test_6_excluded`, `test_2_ranking_ignores_goal_and_decline` |
| 4.11 | `check_plan` flags (owners are member ids; name matching is void) | `tools/plan_check.py`, run at Organize notes, Save draft and Confirm meeting record | ✅ | `test_11_plan_check`, `test_plan_tools.py` |
| 4.12 | `kpi_evidence` (years, `next_value`), `model_view` for `review_summary` | `tools/evidence.py` | ✅ (Q12 evidence: OPEN_ITEMS #54) | `test_12_kpi_evidence_annual`, `test_plan_tools.py` |
| 4.15 | Reminder previews, regenerated on every change | `tools/reminders.py` | ✅ | `test_plan_tools.py`, `test_agent_handoffs.py` |
| 4.13 | `q12_evidence` | `tools/evidence.py` | ✅ | `test_q12_evidence_needs_newer_survey_above_min_n` |
| 4.13 | evidence display strings | `api/views.py`, `tools/evidence.py` | ✅ | `test_plan_tools.py` |
| 4.14 | product success measures, Metrics page | `tools/product_kpis.py`, `/metrics` | ✅ | `test_product_kpis.py` |

## SPEC 5: workflow

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 5.1 | step in DB; changing screens never changes step | `cycles.step`; GET endpoints read only | ✅ | `test_navigation_never_changes_step` |
| 5.2 | all 15 actions registered with allowed steps and step changes | `core/state_machine.ACTIONS` | ✅ | `test_every_spec_action_is_registered` |
| 5.2 | requirements per action, in order | `core/state_machine.first_unmet` | ✅ | `test_focus_items_and_notes_requirements`, `test_ranking_requirement_strings` |
| 5.2 | Set goal (goal, baseline, ranking if MIN_N, cards draft, 0→1) | `_set_goal` | ✅ | `test_set_goal_*`, `test_7_min_n` |
| 5.2 | Generate kit, Save kit edits, Organize notes, Save/Confirm meeting, Save review draft, Draft review summary, Confirm review, Keep going, New focus | `core/state_machine.py` | ✅ | `test_plan_followup.py`, `test_coach.py`, `test_cycle_end.py` |
| 5.2 | Change goal (SAME_DISCUSSION_QUESTION; Yes: new goal row, `replaced_on`, drafts `needs_review`; No: decision record at step 5, close cycle, new cycle as Set goal) | `_change_goal`, Results goal card | ✅ | `test_change_goal_*` |
| 5.2 | Adjust the plan, Reschedule, Edit record, Regenerate | `core/state_machine.py` | ✅ | `test_adjust_plan.py`, `test_strict_flow.py`, `test_kit_regenerate.py` |
| 5.2 | Use new survey | step checks only; no button calls it. A new cycle uses the newest survey | 🟡 | `test_state_machine.py` |
| 5.3.1 / 5.3.8 | NOT_NOW → first unmet requirement → step map; nothing written | `gate`, `run_action` | ✅ | `test_after_allowed_steps_is_not_now`, `test_before_allowed_steps`, `test_requirement_comes_before_step_map`, `test_blocked_actions_write_nothing` |
| 5.3.2 | changed by task 07: a step not reached is a preview, a finished step is read-only with Edit; no grey buttons on an open step; chat on every screen; step indicator | `frontend/lib/flow.ts`, `components/flow.tsx` | ✅ 2026-10-30 | `test_strict_flow.py`, browser check |
| 5.3.4 | no model output changes step / record / preference | router returns text only | ✅ | `test_chat_with_fake_llm` |
| 5.3.5 | MIN_N: goal written, step 1, no ranking; MIN_N requirement string | `_set_goal`, `ranking_requirement` | ✅ | `test_7_min_n`, `test_ranking_requirement_strings` |
| 5.3.7 | commitment reconciliation | `_confirm_meeting` (Edit on step 5, rules of SPEC 15.3) | ✅ 2026-10-30 | `test_strict_flow.py` |
| 5.2 | Keep going, New focus (button "Finish this cycle"), Carry-over choice; Change goal "No" closes with `cycle_close` and carry-overs | `core/state_machine.py` | ✅ 2026-10-28 | `test_cycle_end.py` |
| 15.1 | Close cycle (built early, one active cycle only) and Delete this cycle (not in SPEC) | `core/state_machine.py`, `components/ManageCycle.tsx` | ✅ 2026-11-01 | `test_cycle_end.py`, browser check |
| 2.3 | `today()` follows the computer's date; `DEMO_TODAY` in `.env` fixes it | `core/clock.py` | ✅ 2026-11-01 | `test_cycle_end.py` |

## SPEC 6: requests and screens

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 6.1 (v1.7) | usage limit → input check → names replaced → Orchestrator `chat` with tools → output check (one rewrite) → display and log | `core/chat_service.py`, `agents/orchestrator.py`, `core/usage.py` (Orchestrator handoff) | ✅ | `tests/test_orchestrator.py`, `tests/test_api_flow.py` |
| 6.1 | fixed messages only in the five cases (REFUSAL_INPUT, MODEL_UNAVAILABLE, CONTENT_FILTERED, OUTPUT_CHECK_FAILED, USAGE_LIMIT_*) | router | ✅ | `test_fixed_message_*` |
| 6.1 | why / screen change / not in docs / individuals answered conversationally | `spec/prompts/orchestrator/chat.md` | ✅ | eval set run on the real model, last on 2026-12-02 (`backend/evals/`) |
| 6.1 | navigation and hand-offs: a "Go to" button, the page never changes by itself | `core/chat_service.py`, `AssistantDrawer.tsx` | ✅ | `test_navigation_*`, `test_handoff_*` |
| 6.2 (v1.7) | chat sources: Score record + year, Gallup doc + page (collapsed, 2 sentences), history date + cycle | router `_sources`, `AssistantDrawer.tsx` | ✅ (sources are not kept in chat history after reload) | `test_tool_routing_and_logging`, `test_history_sources` |
| 6.2 | header: team switcher, Decision History entry, step progress ("Now: …"; sidebar marks done/current) | `TopBar.tsx`, `Sidebar.tsx` | ✅ | browser |
| 6.2 | switcher lists all teams, "Demo mode: all teams" (Demo Profile) | `TopBar.tsx` | ✅ | browser |
| 6.3 | fixed messages word for word | `core/messages.py`, served by `GET /api/messages` | ✅ 🔀D6 | `test_*` compare `msg(...)` |
| 6.4 | fixed area: goal bar, overall, 3 cards (mean, percentile, change, why, goal context, Decline, tie note), full table Q00–Q12 with level filter, notes | `frontend/app/results/page.tsx`, `api/views.results` | ✅ | browser |
| 6.4 | at step 0 only goal bar + full table | same | ✅ | browser |
| 6.4 | configurable area, Interface Agent | — | ➖ | — |
| 6.5 | Screen 2 kit content | `frontend/app/kit/page.tsx` | ✅ | `test_coach.py` |
| 6.5 | Screen 3 notes, reasons, commitments table, plan check, first review date | `frontend/app/meeting/page.tsx` | ✅ | `test_plan_followup.py` |
| 6.5 | Screen 4 statuses, two questions, three kinds of evidence, EVIDENCE_NOTE | `frontend/app/track/page.tsx`, `review/page.tsx` | ✅ | `test_team_check.py`, `test_plan_tools.py` |
| 6.5 | Decision History read-only timeline | `frontend/app/history/page.tsx` | ✅ | browser |
| task §3 | Dashboard and Score record (read-only, MIN_N per year) | `frontend/app/page.tsx`, `frontend/app/scores/page.tsx` | ✅ | browser |

## SPEC 7: agents (exactly four)

| § | mode | status | proof |
| --- | --- | --- | --- |
| 7 | agents never read/write tables or call each other | ✅ `agents/*` have no DB access; `core/dispatch.py` builds inputs and writes drafts | grep: no `con.` in `agents/` |
| 7 | prompt per mode, `version:` first line, shared rules first | ✅ `spec/prompts/`, `llm/prompt_loader.py` | — |
| 7.1 | Orchestrator `chat`: tools, at most 3 calls, `request_handoff` → `{available: false, page}` | ✅ task 04 | `test_at_most_three_tool_calls_per_message`, `test_handoff_*` |
| 7.3 | Coach `generate_kit`: ticked topics, 20–60 minutes, self-reflection rule, passages via `kit_chunks`, template fallback | ✅ task 06 (`agents/coach.py`, `dispatch.write_kit`, `GET /kit`) | `test_coach.py`, `test_kit_and_notes_requirements`, `test_kit_route_offers_the_lengths_and_the_draft` |
| 7.2 | Results Analysis `card_rationales` (ids/roles = ranking; fallback CARD_FALLBACK) | ✅ with Gallup passages, Decision History and app commitments, explanation (task 06) | `test_results_analysis.py` |
| 7.3 | `adjust_kit` | ✅ | `test_handoffs.py` |
| 7.4 | Plan & Follow-up `extract_notes`, `review_summary` | ✅ task 06; three output fields pending team approval (OPEN_ITEMS #52) | `test_plan_followup.py`, `test_plan_tools.py`, `test_agent_handoffs.py` |
| 7.4 | `plan_check_text`, assistant modes | ✅ | `test_handoffs.py` |

## SPEC 8: tools

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 8.1 | code-only functions | `tools/`, `core/` | ✅ (some have other names than in SPEC 8.1; actions run through `core/state_machine.py`) | `test_plan_tools.py`, `test_product_kpis.py` |
| 8.2 (v1.7) | 8 data tools + `search_gallup_docs` + `request_handoff`; code computes, `calculate` only on tool numbers | `tools/chat_tools.py` (handoff) | ✅ (`search_gallup_docs` needs the Gallup PDFs on the computer) | `tests/test_chat_tools.py` |
| 8.3 | Text-to-SQL sandbox: one team's rows in memory, SELECT only, known tables/columns, 100 rows, 1 s, SQL logged | `tools/sandbox.py` | ✅ (reads `data/agent.db`, built by task 03 B1) | `tests/test_chat_sandbox.py` |
| 8 | schemas without team_id/cycle_id; the session team injected, a model team_id dropped | `tools/chat_tools.py` | ✅ | `test_chat_tools.py` (`test_tool_specs_never_mention_a_team_id`, `test_team_id_from_the_model_is_dropped_…`) |

## SPEC 9: guards

| § | requirement | where | status | proof |
| --- | --- | --- | --- | --- |
| 9.1 | injection patterns, profanity (team list), chat → REFUSAL_INPUT, text → INPUT_BLOCKED (kit edits, meeting-draft edits, review answers and summary, before saving; red team RT-03), logged; notes: instruction sentences left out of the model input and logged (#85) | `guard/input.py`, router, `core/state_machine.py` `blocked_input` | ✅ | `test_14_input_guard`, `test_chat_guards_and_no_model`, `tests/test_input_check_paths.py` |
| 9.2 | rules 1–10 | `guard/output.py`, `guard/defaults.py` | ✅ (quote rule ignores trailing punctuation inside quotes) | `test_10_*`, `test_quote_with_trailing_punctuation_inside` |
| 9.2 | retry once with reasons, then fallback, logged | `core/agent_runner.py` | ✅ | `test_card_rationales_bad_output_retries_then_falls_back` |
| 9.3 | number tokens, placeholder grammar, `fill_placeholders` | `guard/output.py`, `tools/placeholders.py` | ✅ | `test_10_*` |
| 9.4 | chat output check: numbers at displayed rounding, public rule numbers, causes, names, other teams, internals, Gallup needs a passage (also framework content without the word "Gallup", #81; passage ids are not numbers), a percentile carries "Synthetic Benchmark" and is not a comparison with other companies or Gallup (#80); the item and the direction of a number are compared (#101) | `guard/chat_output.py` (handoff), `guard/chat_claims.py` | ✅ | `tests/test_chat_output.py`, `tests/test_chat_claims.py`, `tests/test_orchestrator.py` |

## SPEC 10: LLM client

| requirement | status |
| --- | --- |
| `openai` AzureOpenAI, Responses API, structured output from Pydantic (parsed in `llm/client.py`) | ✅ 🔀D1 (instructor guide overrides SPEC 10 env names) |
| timeout 30 s; 429 backoff (max 2); 5xx one retry; empty output retry once | ✅ `llm/client.py` |
| content filter (error or `incomplete_details`) → CONTENT_FILTERED; missing key → MODEL_UNAVAILABLE; never crash | ✅ `test_client_without_key_falls_back` |
| 401/403 reported (AUTH_ERROR, logged) | ✅ |
| model only after click or chat send | ✅ no GET endpoint calls a model |
| chat function calling (`responses.create` with `tools`, `tool_choice` none after 3 calls); tokens logged | ✅ `llm/chat_client.py`; run on the real deployment in every evaluation |
| usage limits 15 / hour per manager, 60 / day per team [TBC] | ✅ `core/usage.py`, `test_fixed_message_usage_limit_*` |
| cache | ➖ |
| canary from `CANARY`, substituted in `shared_rules.md` | ✅ |

## SPEC 11: retrieval

| requirement | status |
| --- | --- |
| `rag/ingest.py` (pypdf, one chunk per section, metadata), `rag/chunks.jsonl` | ✅ chunks follow the handouts' sections (one per item, step or sign); item sections are 32–94 words, one chunk each (SPEC 11 updated 2026-11-16, #91) · `tests/test_rag.py`, `tests/test_rag_layout.py` |
| `search_gallup_docs` BM25 with filters | ✅ `rag/qa_service.py` (second search by intent, named item filter) · `tests/test_rag_qa.py`, `tests/test_rag_layout.py` |
| Fallback: fewer than 2 passages for an item → item text + level name | ✅ `rag/retriever.py` `search()` |
| Hybrid 0.5 BM25 + 0.5 `text-embedding-3-small` | ✅ `rag/embeddings.py`, `rag/retriever.py` `_scores` (absolute 0..1 scale); BM25 alone without a key · `tests/test_rag_layout.py` |
| Nothing relevant → say the documents don't cover it | ✅ weak matches (under 25% of the best) are left out; a question of only source words ("Gallup says") finds nothing |

## SPEC 12: layout

`AGENTS.md` has the folder map, and every folder's README lists its files (`test_readmes.py` checks it). `pipeline/` is SPEC's
`data/`; `prompts/` and the guard lists are in `spec/`. 🔀D1: `frontend/` + `api/` replace `app/`. There is no LLM cache.

## SPEC 13: acceptance tests

| # | status | test |
| --- | --- | --- |
| 1 | ✅ | `test_1_ranking`, `test_1_sensitivity` |
| 2 | ✅ | `test_2_decline`, `test_2_ranking_ignores_goal_and_decline` |
| 3 | ✅ | `test_3_levels` |
| 4 | ✅ | `test_4_overall` |
| 5 | ✅ | `test_5_percentile_format` |
| 6 | ✅ | `test_6_excluded` |
| 7 | ✅ | `test_7_min_n` |
| 8 | ✅ | `test_state_machine.py` |
| 9 | ✅ edits after a confirmation write a new version | `test_strict_flow.py` |
| 10 | ✅ | `test_10_*` |
| 11 | ✅ | `test_11_plan_check` |
| 12 | ✅ annual version | `test_12_kpi_evidence_annual` |
| 13 | ✅ executor part (Interface part ➖) | `test_13_*` |
| 14 | ✅ | `test_14_input_guard` |
| 15 | ➖ | — |
| 16 | ✅ | `test_16_agenda_minutes` |

The table above uses the old numbering. Coverage of SPEC v1.7 13 #1–28, item by item with the gaps of that day, is in `backend/evals/results/unit_tests_2026-11-13.md` (Evaluation v5.1, 3.1). #28 (`scripts/demo_walkthrough.py`) ✅ 2026-11-13: `test_demo_walkthrough.py`.

## SPEC 15: later features (all built)

| § | requirement | where | status | test |
| --- | --- | --- | --- | --- |
| 15.2 | Step 3 Invite the team: date, time, length, place; `invite_message` (no survey numbers, template fallback); `invites`; replies and Remind | `core/team_input.py`, `/invite` | ✅ optional; sent from the manager's own email app (OPEN_ITEMS #60) | `test_team_input.py` |
| 15.2 | Step 4 Gather input: anonymous form, closes at the meeting, `FORM_HIDDEN` below FORM_MIN_N, random order, `form_themes`, "Add to the meeting kit" | `core/team_input.py`, `/input`, `/form` | ✅ optional (OPEN_ITEMS #60) | `test_team_input.py` |
| 15.1, 15.3 | Several cycles, Adjust the plan, Reschedule, Edit record, `adjust_kit`, `plan_check_text`, assistant modes, Metrics page | `core/state_machine.py`, `core/dispatch.py`, `tools/product_kpis.py` | ✅ | `test_several_cycles.py`, `test_adjust_plan.py`, `test_handoffs.py`, `test_product_kpis.py` |

## AGENTS.md hard rules

| rule | status | where enforced |
| --- | --- | --- |
| 1 model never sees raw statistics | ✅ | `tools/model_tools.py`, guard rule 2; `test_model_tools_return_no_raw_statistics` |
| 2 Pydantic per mode + `validate_output` | ✅ | `agents/schemas.py`, `core/agent_runner.py` |
| 3 four agents; no DB in agents | ✅ (fixed 2026-10-14: runner and router moved to `core/`) | `core/dispatch.py` |
| 4 no team_id/cycle_id in tool schemas | ✅ | `test_13_*` |
| 5 only the listed actions move the step; strict flow (task 07) | ✅ | `core/state_machine.py`, `frontend/lib/flow.ts` |
| 6 model output only drafts; records never overwritten | ✅ | `core/records.py` |
| 7 model only on click or chat | ✅ | `api/main.py` (POST only) |
| 8 Decimal, dtype=str, ROUND_HALF_UP, average ranks | ✅ | `tools/`, `api/views._pct` |
| 9 Q12 verbatim (PDF authority) | ✅ 🔀D5 | `test_q12_wording_follows_gallup_pdf` |
| 10 no individual data / splits / cross-team | ✅ | `test_app_db_has_no_row_level_data`; UI footers |
| 12 secrets | ✅ | `test_no_secret_*` |
| 12 dependencies | ✅ | `pyproject.toml`, `frontend/package.json` |
| 13 tests with every change; SPEC 13 passes | ✅ | CI `.github/workflows/test.yml` |
| 14 English; fixed messages word for word | ✅ 🔀D6 | `GET /api/messages` |
| 15 goal never affects ranking; Synthetic Benchmark label | ✅ | `test_2_ranking_ignores_goal_and_decline`; notes on every percentile view |
| 16 business dates from `clock.today()` | ✅ | grep: no `date.today()` outside `core/clock.py` |
| humans own prompts' rules, guard lists, eval answers | ✅ the guard's word-list files are empty; the built-in minimum lists apply | `spec/prompts/`, `spec/word_lists/` |
