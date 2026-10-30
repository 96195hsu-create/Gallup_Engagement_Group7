# Task 06 — Integrate the four agent handoffs (RAG, Results Analysis, Coach, Plan & Follow-up) and bring the chat to SPEC v1.8

Owner: Jessie (Orchestrator + Results Analysis; integration). Prepared 2026-10-27. Start with:
"Read AGENTS.md, then do `_handoff/06_INTEGRATE_AGENT_HANDOFFS.md`." Copy this file to the folder where the
repository keeps its task files (`docs/tasks/` or `spec/tasks/`) in your first commit.

## Goal

One build of the app where every agent mode runs on SPEC v1.8 rules with the teammates' work merged:
retrieval feeds the cards, the kit and the chat; the cards carry passages, Decision History and an explanation; the kit
can be created (20/30/45/60 minutes); notes, reminders, plan check and review summary follow SPEC 4.11, 4.15 and 7.4;
the chat keeps **one** implementation and passes the behaviour checklist in Part 6. Nothing here changes the data
pipeline, the step numbering or the database schema (tasks 03 and 05).

## Rules for this task

- AGENTS.md, `00_READ_FIRST.md` and SPEC v1.8 apply. Where this file differs from SPEC, follow this file for this
  task and add the difference to `OPEN_ITEMS.md`. Where an `inputs/` file differs from this file, this file wins.
- Plan → build → test → fix; log every part in `PROGRESS.md` (what changed, test command, result).
- One commit per part, after its tests pass. Never weaken, skip or delete a test to make it pass; a test that
  describes void behaviour (00_READ_FIRST) is replaced by one for the SPEC v1.8 behaviour, and the PR says so.
- Tests use FakeLLM only. Do not call the model. Do not read `Dataset/dev/`. The key stays only in
  `GW_AZURE_OPENAI_KEY`; nothing you write contains it.
- Do not write team-owned text: the "Must not" sections of the Coach and Plan prompts, `shared_rules.md`, word lists,
  eval-set answers. Leave their stubs (`# TBD: owned by the team`).
- Never overwrite a repository file blindly with a file from `inputs/`. Compare first (`git diff --no-index`), keep
  newer unrelated work in the repository, and bring over the changes this task lists.

## What is in `_handoff/`

| path | what it is | how to use it |
| --- | --- | --- |
| `inputs/rag/` | RAG (teammate), fixed: SPEC 11 fallback inside `search()`, index cache, `for_model()`, no model call in `rag/` | copy (Part 1) |
| `inputs/results_analysis/` | Results Analysis `card_rationales` (Jessie) | copy (Part 3) |
| `inputs/conversation_coach/` | Coach `generate_kit` (teammate), fixed: 60 minutes from config, ticked topics, self-reflection rule, `kit_chunks()`; `gallup_qa` removed | copy (Part 4) |
| `inputs/plan_followup/` | Plan & Follow-up agent and tools (teammate), fixed: reminders, plan check, evidence, notes contract, review input | copy (Part 5) |
| `inputs/shared/` | Shared files: the Plan teammate's copies of 2026-10-26 plus the integration edits in `INTEGRATION_EDITS.diff`; `snippets/` holds code to add to a repository file that is not in this package | merge (Parts 2–5, 7) |
| `reference/orchestrator_chat/` | Jessie's SPEC v1.8 chat implementation with 60 test cases (stand-in host) | reference for Part 6; do not add a second chat stack |
| `reference/plan_shared_original_2026-10-26/` | The Plan teammate's shared files before the integration edits | for comparison only |
| `reference/rag_repo_copies/` | Repository files that came with the RAG handoff (`test_chat_tools.py`, tests README, `.gitignore`, README) | Part 1 takes one test change from them |
| `SPEC_PATCH_7_4.md` | Proposed SPEC text for three `MeetingDraft` fields | Part 5 |
| `REVIEW_FINDINGS.md` | Every review finding and where it is handled | background |

All `inputs/` and `reference/` tests passed together in a stand-in host (152 test cases); the shared step 5–7 code
passed a smoke run against stub repository modules. Nothing was run in this repository: Part 0 finds the differences.
The tests that need the app database (`test_plan_followup.py`, `test_state_machine.py`) run only here.

## Part 0 — Baseline and map

1. Branch `integrate/agent-handoffs`.
2. Run the full back-end suite and the front-end check; write the pass/fail counts to `PROGRESS.md`.
3. In `CODEMAP.md`, record which of these exist and what they export: `core/router.py`, `core/chat_service.py`,
   `tools/executor.py`, `tools/sandbox.py`, `tools/chat_tools.py`, `guard/chat_check.py`, `guard/chat_output.py`,
   `core/usage.py`, `llm/client.py` (function calling?), `agents/{orchestrator,results_analysis,coach,plan_followup}.py`,
   `rag/*`, `5_app_integration/sql_tool.py`, `core/dispatch.py` (`write_cards`, `organize_notes`, `draft_review_summary`),
   the `carryovers` table, `config.AGENT_DB`, `config.KIT_MINUTES_OPTIONS`, `config.RAG_K_*`.
4. For every file in `inputs/shared/`, diff the repository file against `reference/plan_shared_original_2026-10-26/`.
   Changes in the repository since 2026-10-26 are other people's work: keep them when you merge.

## Part 1 — RAG

1. Copy `inputs/rag/backend/rag/{retriever.py,ingest.py,qa_service.py,README.md}` and
   `inputs/rag/backend/tests/{test_rag.py,test_rag_qa.py}` over the repository's versions. Put `README_RAG.md` at the
   repository root (the root README links to it).
2. `.gitignore`: make sure `__MACOSX/`, `.Rhistory`, `/backend/rag/chunks.jsonl` and `backend/rag/sources/*`
   (except its README) are ignored.
3. Root `README.md`, row "RAG": status "BM25 over d01–d04; used by the cards, the kit and the chat".
4. The chat tool `search_gallup_docs` (in the repository's executor) calls
   `rag.qa_service.retrieve_evidence(query, k=<remaining of RAG_K_CHAT>, item_id=, level=, doc=)` and returns
   `rag.retriever.for_model(...)` fields only.
5. In the repository's `tests/test_chat_tools.py`, change only `test_gallup_search_with_no_sources_is_empty` to the
   version in `reference/rag_repo_copies/test_chat_tools.py` (it points `CHUNKS_FILE` at a missing file). Do not copy
   the rest of that file.
6. Nothing may import `answer_gallup_question` or call a model from `rag/` (`test_rag_qa.py::test_no_model_call_in_rag`).

Done when `test_rag.py`, `test_rag_qa.py` and the chat tool tests pass.

## Part 2 — Shared schemas and the output guard

1. `agents/schemas.py`: add `RankingExplanation` and `Cards.explanation: RankingExplanation | None` (SPEC 7.2), as
   in `inputs/shared/backend/agents/schemas.py`. Nothing else changes here; `QA` and `ScreenAction` go in Part 8.
2. `guard/output.py`: add `GuardContext.extra_checks` and run them at the end of `validate_output`, as in
   `inputs/shared/backend/guard/output.py`. The agents of Parts 3–5 put their own output contract there (for example
   "focus items are this cycle's items"), so a failure gets the runner's one regeneration with the reasons (SPEC 9.2).
   They also check again after the runner as a safety net. Run the guard tests.

## Part 3 — Results Analysis

1. Copy `inputs/results_analysis/backend/agents/results_analysis.py`, `.../tests/test_results_analysis.py` and
   `inputs/results_analysis/spec/prompts/results_analysis/card_rationales.md`. If the repository's prompt has a
   higher `version:`, use that number + 1. The prompt's "Must not" section was written by Jessie: say in the PR that
   it needs the team's review.
2. `core/dispatch.write_cards`: take the version in `inputs/shared/backend/core/dispatch.py`: passages per pick through
   `card_chunks(picks, search, item_text, k=RAG_K_CARD)`; Decision History through
   `history_from_agent_db(config.AGENT_DB, team_id)` + `history_for_model`; `ctx.allowed_chunks` = the passages;
   history texts added to `non_stat_inputs`. Scores, organization means, owners and notes never reach the model.
3. `write_cards` runs at Set goal and at Change goal "No" (the repository's `_change_goal` already ends in
   `_set_goal`). Use new survey and New focus are not built yet: add an `OPEN_ITEMS.md` line that they must call
   `write_cards` when task 03 builds them.
4. Step 1 must render cards whose `explanation` is `None` (fallback): the "Why these three?" table shows no AI text
   then. Add a test or a front-end check.

Done when `test_results_analysis.py` passes and a FakeLLM Set goal writes a `cards` draft with passages in the logged
input and an explanation.

## Part 4 — Conversation Coach

1. Copy `inputs/conversation_coach/backend/agents/coach.py`, `.../tests/test_coach.py` and
   `inputs/conversation_coach/spec/prompts/coach/generate_kit.md` (version 3, or repository version + 1).
2. Delete `tests/test_coach_qa.py`, `prompts/coach/gallup_qa.md` and every caller of `coach.gallup_qa` (void in
   v1.8). Remove the message keys `CLARIFY_GENERIC` and `NOT_IN_DOCS` if nothing else uses them.
3. `config.py`: `KIT_MINUTES_OPTIONS = (20, 30, 45, 60)`, `KIT_DEFAULT_MINUTES = 30`, `RAG_K_KIT_ITEM = 3`,
   `RAG_K_KIT_AGENDA = 2` (add only what is missing). The step 2 length selector offers the options from the API, not a
   literal list.
4. Merge the "Create the kit" action from `inputs/shared`: the `generate_kit` requirement (1 or 2 distinct ids from
   this cycle's two opportunities), `state_machine._generate_kit` (step 1 → 2 only from step 1),
   `dispatch.write_kit` (body `{opportunities, minutes}`; the strength is always ticked; passages through
   `coach.kit_chunks`; `ctx.allowed_chunks`; "Last time on {item}" from agent.db history and earlier app commitments;
   brought carry-overs without owners; `sources` with document and page; empty "Questions from the team"), and
   `GET /api/teams/{team_id}/kit` (`views.kit`: draft, this cycle's items with role, `minutes_options`).
5. Bind the step 2 page to that route (`api.kit`, type `KitData` in `inputs/shared/frontend/lib/api.ts`): the length
   selector uses `minutes_options` and `default_minutes`; the kit shows the `Kit` fields plus
   `ticked_items`, `minutes`, `sources`, `last_time`, `carryovers`, `questions_from_team`, `model_error`. Questions are
   labelled "Gallup" with the source from `sources` (document, page) or "Project-authored"; "For you, before" shows
   only when `self_reflection` is not empty. If the page needs another field, add it to `write_kit` and say so in the
   PR.
6. New tests (repository style, FakeLLM): Create the kit at step 1 writes a kit draft and moves 1 → 2; without a key
   the template agenda sums to the length; 60 minutes is accepted; 25 → `MISSING_PREREQ` "choose a meeting length";
   a ticked Q04 with an empty `self_reflection` from the model → template fallback.

## Part 5 — Plan & Follow-up and the shared step 5–7 files

1. Copy `inputs/plan_followup/backend/agents/plan_followup.py`, `tools/{plan_check,evidence,reminders}.py`,
   `plan_followup_agent/`, `tests/test_plan_followup.py`, `tests/test_plan_tools.py` and the two prompts
   (`extract_notes.md` version 2).
2. Merge the shared files from `inputs/shared/` (`core/state_machine.py`, `core/dispatch.py`, `api/main.py`,
   `api/views.py`, `pipeline/build_agent_db.py`, `tests/test_state_machine.py`, the four pages `meeting`, `track`,
   `review`, `history`, `components/useAction.tsx`, `lib/api.ts`). They contain the teammate's step 5–7 work plus the
   integration edits in `INTEGRATION_EDITS.diff`:
   - Plan check: `CommitmentIn(owner_member_id=...)`; an owner counts only if they are a member of this team; the
     name-matching `is_manager()` is gone (void). Organize notes runs the plan check on the draft (SPEC 5.2).
   - Confirm meeting record: focus items must be this cycle's items. Carry-overs are taken **from the server**
     (`_brought_carryovers`: `carryovers` rows with `choice = 'bring'` into this cycle), never from the client's flag:
     such a row keeps its id, text, progress and status, moves to this cycle (no new row), may get a new owner or due
     date, is exempt from the focus-item link rule, and adds its item as a focus item when it is one of this cycle's
     items and there is room (SPEC 5.2). The meeting record stores the final focus items.
   - "No AI suggestion left unaccepted" also covers a suggested due date and a suggested first review date.
   - Organize notes: first review date = the manager's, else the date from the notes (an AI suggestion when the notes
     did not state it), else meeting date + REVIEW_DEFAULT_DAYS. Brought carry-overs (with owner and due date) come
     first in the draft; the fallback is them alone.
   - `draft_review_summary`: goal label (not the metric id); the statuses being drafted; KPI evidence reduced to status
     and direction (`tools.evidence.model_view`; "same" when the displayed change is 0); no display value reaches the
     model; a failed call keeps the summary the manager typed.
   - Reminders regenerated at Confirm review, when a cycle closes (Change goal "No") and when the demo date changes.
   - Meeting page: rows keep `commitment_id` / `carried_over`; a carry-over shows its item read-only; a suggested due
     date has its own "AI suggestion" chip (Remove clears only the date); the first review date shows its chip.
     `lib/api.ts`: those fields, and `ChatReply.table`.
   - `tests/test_state_machine.py`: the kit test now expects the kit draft instead of `NotBuilt`.
   - The KPI change rule moves from `api/views.py::_kpi_change` to `tools/stats.py::kpi_change` (core code needs it;
     core must not import from the API layer): add the function from `inputs/shared/snippets/tools_stats_kpi_change.py`
     to `tools/stats.py` unchanged; `views.py` imports it.
   - Suggestion flags: model drafts use `first_review_date_is_suggestion` / `due_date_is_suggestion`; what the page
     sends back uses `first_review_date_ai_suggestion` / `due_date_ai_suggestion`; the page reads both. Organize notes
     treats the body's first review date as the manager's only when `first_review_date_ai_suggestion` is false.
   - "Last time on {item}" leaves out this cycle's own commitments and the brought carry-overs (listed separately).
3. Apply `SPEC_PATCH_7_4.md` to SPEC 7.4 in the same PR and write in the PR description: "SPEC 7.4 change needs team
   approval". If the team rejects it, remove the three fields as that file describes.
4. Reminders (SPEC 4.15) must also be regenerated wherever the app lets the manager change a due date or an owner
   after confirmation, and when Keep going / New focus are built (task 03). Add any call that is missing.
5. `OPEN_ITEMS.md`, one line each:
   - the `carryovers` table and the Carry-over choice action are task 03; until then no carry-over reaches notes or
     the kit;
   - `q12_evidence` needs the survey list with MIN_N: `_review_evidence_for_model` passes no Q12 items until task 03/05;
     `views.review_evidence` should show `kpi_evidence` / `evidence_values` and the review record should freeze them
     (SPEC 4.12, 4.13);
   - teammate code that differs from SPEC and is not changed here: the "Choose a status." text and the `NOT_NOW`
     reasons (SPEC 6.4 wording); `gate()` checks the first unmet requirement before the step map, while SPEC 5.3.1
     lists the step map first (and a test asserts the current order); review actions return `step=5` while the cycle
     stays at internal step 4; the commitment text rule `ACTION_ASSIGNMENT_PREFIX` also rejects plain sentences such as
     "Retros will include…".
6. New tests: a brought carry-over is moved, not duplicated, and a forged `carried_over` id from the client is
   ignored (insert a `carryovers` row in the test if the table exists; otherwise skip with the OPEN_ITEMS number); a
   focus item outside this cycle's items → `MISSING_PREREQ`; an owner from another team is not stored; an unaccepted
   suggested due date blocks Confirm; with FakeLLM, the `review_summary` input contains no KPI value (for the demo, no
   "71.8").

Done when `test_plan_followup.py`, `test_plan_tools.py`, `test_state_machine.py` and the new tests pass.

## Part 6 — Orchestrator chat: one implementation, SPEC v1.8 behaviour

The repository already has a task 04 chat (`core/router.py`, `tools/executor.py`, `tools/sandbox.py`,
`guard/chat_check.py`, tests `test_chat_*`). **Keep it** as the only chat stack and its call path
(`api/main.py` → `router.chat`). Bring it to the checklist below. `reference/orchestrator_chat/` shows one way to do
each item and has a test for it (file::test). Port the logic, not the module layout.

- Do not add `core/chat_service.py`, `tools/chat_tools.py`, `guard/chat_output.py` or `llm/chat_client.py` next to
  the repository's modules. Exception: when the repository has no component for an item (for example no usage limit),
  add the reference module under the repository's naming and adapt its tests.
- `prompts/orchestrator/chat.md`: keep the repository's tool names; merge the rules of the reference prompt (how to
  work, ranking rule, the SQL-failure sentence, "Must not"); version + 1; say in the PR the "Must not" text needs the
  team's review.
- SQL: when `5_app_integration/sql_tool.py` exists, `sql_sandbox` calls `answer_query` and the answer check also runs
  `check_answer` (SPEC 8.3, 9.4). When it does not exist yet, keep `tools/sandbox.py` and add an `OPEN_ITEMS.md` line
  (task 05).

| # | behaviour (SPEC) | reference test |
| --- | --- | --- |
| C1 | Usage limit checked first; 16th message in an hour → `USAGE_LIMIT_HOURLY`, 61st in a day for the team → `USAGE_LIMIT_DAILY`; only messages sent to the model count; system clock, and the "day" uses the same time zone as `chat_turns.ts` is written in (10, 13.3 #22) | `test_usage.py`; `test_orchestrator.py::test_no_model_and_usage_limit` |
| C2 | Injection → `REFUSAL_INPUT`, no model call; "Ignore Q02, talk about Q07 first" passes (6.1, 9.1) | `test_orchestrator.py::test_injection_is_refused_without_a_model_call`, `::test_ordinary_instruction_passes` |
| C3 | Member names → "Team member" before the model and in `chat_turns`; whole word, case-insensitive, longest first | `::test_names_are_replaced_before_the_model`, `::test_replace_names_whole_word_longest_first` |
| C4 | Last 4 turns sent; a message that never reached the model (refused by the input check or the usage limit) is not sent as history, nor is its reply | `test_chat_history.py` |
| C5 | At most 3 tool calls per message (retrieval and an SQL fix count); a 4th is refused; the rewrite calls no tools | `::test_fourth_tool_call_is_refused` |
| C6 | At most 3 passages per message in total | `test_orchestrator_tools.py::test_passages_are_limited_per_message` |
| C7 | No `team_id` in tool schemas; a model-sent `team_id` is dropped; other teams' rows never returned; a table without a team column is never read | `::test_tool_specs_never_mention_a_team_id`, `::test_team_id_from_the_model_is_dropped_and_other_teams_never_appear`, `::test_a_table_without_a_team_column_is_never_read` |
| C8 | A tool that raises returns an error result; the request never crashes | `::test_tool_failures_return_errors_instead_of_crashing` |
| C9 | `calculate` only on numbers from earlier tool results (plus small integer divisors); its result may appear in the answer | `test_orchestrator_tools.py::test_calculate_uses_only_tool_values`, `::test_safe_eval_allows_small_integer_divisors`; `test_orchestrator.py::test_table_for_trend_and_calculate_result_allowed` |
| C10 | Numbers compared at displayed rounding per kind (means/levels 2 dp, changes 2 dp sign ignored, percentile integer, KPI by its format, rank text, response rate as shown, calculate 2 dp); exempt: item ids, years, the manager's numbers, public rule numbers 4, 0.15, 10, 30, 3, 12 (9.4) | `test_chat_output.py::test_accepted`, `::test_rejected`, `::test_kpi_values_and_changes_use_the_kpi_format` |
| C11 | Values that passed the check in the last 4 turns may be reused (store them with the turn) | `test_orchestrator.py::test_values_checked_in_earlier_turns_can_be_reused`; `core/chat_service.py::_recent_turns` |
| C12 | Rejects causal and possible-cause phrases, individuals, replaced member names, other team names (2+ words, case-sensitive), canary, internal names, SQL text; ordinary words ("compared", "calculated", "select … from the item list") pass; a Gallup statement needs a passage retrieved in this message; "The Gallup materials I have don't cover that." passes | `test_chat_output.py::test_rejected`, `::test_ordinary_wording_is_not_flagged`, `::test_numbers_from_the_managers_message_and_gallup_with_a_passage_are_allowed`; `test_orchestrator.py::test_gallup_answer_needs_a_retrieved_passage` |
| C13 | An answer built on SQL results also passes `check_answer` (when `sql_tool.py` exists) | `agents/orchestrator.py::_sql_check` |
| C14 | One rewrite with the reasons, then `OUTPUT_CHECK_FAILED` | `::test_wrong_rounding_is_rewritten_once_then_fixed_message` |
| C15 | `request_handoff` in Demo 0 → `available: false` and a "Go to {page}" button; nothing else changes | `::test_handoff_in_demo_0_gives_a_button_and_changes_nothing`; `test_orchestrator_tools.py::test_handoff_is_not_available_in_demo_0_and_go_to_sets_a_button` |
| C16 | "Show me Q07 over the years" → a table in the reply (labelled columns, display rounding), only when asked | `test_orchestrator_tools.py::test_table_only_when_asked_and_at_display_rounding` |
| C17 | Sources by code: "Data source: {page} {year}" with a button; Gallup document + page, collapsed, expanding to 1–2 sentences (`excerpt`); history date | `agents/orchestrator.py::_sources`; `test_orchestrator_tools.py::test_gallup_sources_carry_a_short_excerpt` |
| C18 | No key → `MODEL_UNAVAILABLE` (not counted); content filter, also an `incomplete_details` filter → `CONTENT_FILTERED`; 429 at most 2 retries; 5xx one retry; empty output one retry (10) | `::test_model_errors_give_fixed_messages`; `llm/chat_client.py` |
| C19 | Only the gw-sb-07 resource (full hostname checked; the URL itself only in config); the key only from the environment; never logged or returned (10, 13.3 #27) | `llm/chat_client.py::AzureChatLLM` |
| C20 | "Latest year" respects `today()` (demo date) | `test_orchestrator_tools.py::test_latest_year_respects_the_demo_date` |
| C21 | `agent_calls` logs tool calls, SQL, chunk ids and tokens; never the key or the hostname | `core/chat_service.py::chat` (the `agent_calls` row) |
| C22 | Tools return the SPEC v1.8 fields (`card_role`, `is_decline`, `answers`, `is_assigned`). While the repository's agent.db still has the void columns (`picked_this_cycle`, `change_vs_prev`, `assigned`), map them to the v1.8 names in one place and add an `OPEN_ITEMS.md` line to drop the mapping in task 05 | `::test_both_agent_db_schemas_map_and_get_item_works` |

For each row: find the repository test that covers it, or write one against the repository's API; then fix the code
until it passes. Record in `PROGRESS.md` one line per row: "already met", "fixed in <file>" or "OPEN_ITEMS #n".

## Part 7 — Front end

1. Chat panel: render `reply.table` under the answer when present; keep the "AI-generated" label, the sources and the
   "Go to" button. The page changes only when the manager clicks the button.
2. Step 2: the length selector (20/30/45/60) and the kit page from Part 4.
3. Step 5: the meeting page from Part 5.
4. Run the front-end check.

## Part 8 — Clean-up and documents

1. Remove `QA` and `ScreenAction` from `agents/schemas.py` if `grep` finds no user; otherwise list them in
   `OPEN_ITEMS.md`.
2. Every folder README names each file in that folder (`test_readmes.py`): add the new files
   (`tools/evidence.py`, `tools/reminders.py`, `tests/test_plan_tools.py`, …) and remove deleted ones.
3. Update `CODEMAP.md`, `PROGRESS.md`, `OPEN_ITEMS.md`.

## Definition of Done

- Full back-end suite and front-end check pass; the counts are in `PROGRESS.md`; no test was skipped or weakened.
- These pass: `test_rag.py`, `test_rag_qa.py`, `test_results_analysis.py`, `test_coach.py`, `test_plan_followup.py`,
  `test_plan_tools.py`, `test_state_machine.py`, the guard tests, the repository's `test_chat_*`, and the new tests of
  Parts 3–6.
- Part 6 table: every row "already met", "fixed" or an `OPEN_ITEMS` number.
- `git grep` (tracked files only, so `_handoff/` is not searched) finds none of these outside SPEC,
  `00_READ_FIRST.md`, `OPEN_ITEMS.md` and tests that assert absence: `gallup_qa`, `answer_gallup_question`,
  `CLARIFY_`, `NOT_IN_DOCS`, `WHY_REDIRECT`, `SCREEN_REQUEST_UNSUPPORTED`, `owner_name`, `def is_manager`.
- Exactly one chat stack: the chat endpoint calls one function, and no unused chat module remains.
- No tracked file matches `\b[0-9a-f]{32}\b` (lockfiles excepted); no file assigns `GW_AZURE_OPENAI_KEY`.
- With no key, every page still works (fallbacks); `scripts/demo_walkthrough.py` passes if it exists.
- Line endings: keep each repository file's existing line endings (several are CRLF).
- PR description lists: what was merged from whom, the SPEC sections covered, the SPEC 7.4 patch (needs approval),
  prompts whose "Must not" text needs the team's review, and the OPEN_ITEMS added.

## Not in this task

- The data pipeline v3.5, MIN_N on team size, the step numbering 1–7 and the agent.db v3.5 columns (tasks 03, 05).
- Use new survey, New focus, Carry-over choice and the `carryovers` table (task 03).
- Gallup website pages in RAG (team decision on pages and permissions first; SPEC 11 "Later").
- Live model checks (`scripts/smoke_azure.py`, the 7 chat questions) and the eval sets: done by a person with the key.
