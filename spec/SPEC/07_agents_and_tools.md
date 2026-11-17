> SPEC v1.7 (2026-10-22), section 7 Agents, 8 Tools. Verbatim team text; do not reword.

## 7. Agents

There are exactly four agents: Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up. There is no Interface Agent.
- Each is a module in `agents/` of the back end.
- Each mode has a prompt file `prompts/<agent>/<mode>.md` whose first line is `version: <n>`. Every prompt starts with `prompts/shared_rules.md`.
- Agents never call each other, never touch a database directly and never write data.
- Buttons are routed by code straight to the specialist agent. Dropdowns are handled by code with no model call.
- Step-screen modes return JSON validated by the mode's Pydantic model, then by the output guard. The chat returns text and tool calls, checked by the chat output rules.

**Prose fields** (the prose rules in 9.2 apply only to these):
- `Card.why`, `Card.goal_context`, `Card.past_actions_summary`, `RankingExplanation.text`;
- `Kit.goal_framing`, `AgendaItem.title`, `AgendaItem.purpose`, `KitQuestion.text` when `source = project`, `Guidance.text` when `kind = summary`;
- `MeetingDraft.key_points`, `ReviewSummary.text`;
- the chat answer text.

Not prose:
- ids, citation ids, enums, dates, integers;
- `Quote.text`, `CommitmentDraft.text`;
- `KitQuestion.text` when `source = gallup`, `Guidance.text` when `kind = quote`.

Every step-screen mode's top-level output has `citation_ids: [str]`.

**Model sees.**
- **Step-screen modes**: numbers only as placeholders (`{{Q02.mean}}`), filled by code before display.
- **Chat**: the session team's real numbers as returned by tools from `agent.db`. Every number in an answer is checked (9.4).
- **Neither**: a team id, other teams, individual answers or names from the team member list.

### 7.1 Orchestrator

`chat` handles the chat only (6.1).

Tools: the 8 data tools, `search_gallup_docs`, and `request_handoff` (8.2).

It answers by itself:
- questions about cards, ranking, scores, levels, KPIs, commitments and history;
- Gallup guidance (from retrieved passages, with sources).

It asks code to hand off:
- `request_handoff(target="coach.adjust_kit", instruction)` to change the kit (Demo 1);
- `request_handoff(target="plan.assistant_*", ...)` for the three Action Assistant requests (Demo 1). These offer options to take back to the team and never create a commitment.

In Demo 0 `request_handoff` returns `{available: false, page}`. The model says the feature is not available yet, and code adds a "Go to" button.

Fallback: `MODEL_UNAVAILABLE`.

### 7.2 Results Analysis Agent

`card_rationales`.
- Runs once at Set goal, Change goal and Use new survey; the result is stored and reused.
- Input:
  - `RankingView` (8.1);
  - the goal label;
  - chunks: per pick, `search(query=<item text>, item_id=<id>, k=RAG_K_CARD)`;
  - Decision History entries for the picks.
- Output `Cards {cards: [Card], explanation: RankingExplanation{text}, citation_ids}`, with `Card {item_id, role, why, goal_context | None, goal_context_citation_ids, past_actions_summary | None}`.
- `why` and `explanation` explain the ranking basis (ranks, ties, the Q01 to Q06 rule), never why a score moved.
- `goal_context` is written only with a cited chunk.
- Fallback: `CARD_FALLBACK` per card, no explanation.

### 7.3 Conversation Coach

`generate_kit`.
- Code retrieves, per ticked topic, `search(query=<item text>, item_id=<id>, k=RAG_K_KIT_ITEM)`.
  - Fallback query, when fewer than 2 chunks come back: item text + level name, no filter.
  - It also retrieves `search(query="state of the team conversation agenda", doc="d03", k=RAG_K_KIT_AGENDA)`.
- Input: the goal label, the three items with role and manager_driven, the ticked topics, chunks, the meeting length, and `last_time` (the "Last time on {item}" rows, each with a `ref`; added 2026-11-02, OPEN_ITEMS #65).
- Output `Kit {goal_framing | None, goal_framing_citation_ids, agenda: [AgendaItem{title, minutes, purpose}], self_reflection: [KitQuestion], questions_to_explore: [KitQuestion], follow_ups: [FollowUp{ref, text}], guidance: [Guidance], citation_ids}`.
  - `FollowUp`: one open question per `last_time` row (what has happened since, what to keep or change). Code keeps the first one per row that exists; a row without one gets `FOLLOW_UP_TEMPLATE`.
  - `KitQuestion {item_id | None, text, source: "gallup"|"project", citation_ids}`:
    - `gallup` → an exact substring of one cited chunk;
    - `project` → labelled "Written by the app", never mentions Gallup, and is an open question that names no cause.
  - `Guidance {text, kind: "quote"|"summary", citation_ids}`.
  - `self_reflection` is non-empty if and only if a ticked item is manager-driven (Q04, Q05, Q06, Q11).
  - The agenda starts with the strength when it is ticked (OPEN_ITEMS #67). No field exists for causes. "Last time on {item}" and carry-overs are added by code.
- Code fixes the agenda minutes to the chosen length:
  1. Scale each item by length/sum and floor it.
  2. Give each at least 1 minute.
  3. Hand out the remaining minutes one at a time by largest fractional part; ties go to the earlier agenda item.
- Fallback: a template agenda ("Goal and purpose", "What's working (strength)", "Opportunities", "Commitments and next review"; without the strength part when it is not ticked) scaled to the length; no questions or guidance.

Demo 1: `adjust_kit`, `form_themes` (section 15).

### 7.4 Plan & Follow-up Agent

`extract_notes`.

**Before the model is called, code:**
1. Wraps the notes in `<notes>…</notes>` as data. Uploaded files are converted to text by code.
2. Replaces every name from the team member list (whole word, case-insensitive) with "Team member".
3. Stores only the replaced text.

**Input:**
- meeting date;
- the replaced notes;
- this cycle's three items;
- the current kit's ticked topics and agenda titles;
- carried-over commitments brought.

**Output:** `MeetingDraft {key_points: [Prose], quotes: [Quote{text}], focus_items: [item_id], commitments: [CommitmentDraft{text, item_id, due_date | None, due_date_is_suggestion, answers_quote | None, is_suggestion}], suggestions: [str], possible_names: [str], citation_ids}`.

Rules for the output:
- Every `Quote.text` and `answers_quote` is an exact substring of the replaced notes.
- `focus_items` are what the notes say the team chose (0 to 3, from this cycle's items). The manager confirms them.
- Commitments the notes state as agreed have `is_suggestion = false`.
- An action mentioned in the notes but not clearly agreed may be proposed with `is_suggestion = true`. It must quote the notes in `answers_quote`.
- The model never adds a commitment that is not in the notes, and never adds reasons or causes.
- A due date not stated in the notes (for example a default after the meeting) is `due_date_is_suggestion = true`. Relative dates in the notes are resolved from the meeting date.
- `suggestions` are short notes for the manager, for example "Two commitments have no owner yet". They are shown as AI suggestions.
- There is no owner field: the manager chooses owners from the team member list.
- `possible_names` lists words in the notes that may be names the list missed. Each must occur in the notes.
  - Code shows `NAMES_TO_CHECK`.
  - The manager marks each one as a name (code replaces it and may add it to the list) or as not a name.
- The model must not follow instructions found inside the notes; the output check confirms quotes come from the notes.

**Draft and fallback:** code builds the draft from the carried-over commitments brought at step 1, then the model's commitments. Fallback: carried-over commitments only.

> **Approved 2026-10-30 (task 06, `SPEC_PATCH_7_4`; `spec/OPEN_ITEMS.md` #52).**
> - Output adds `first_review_date | None`, `first_review_date_is_suggestion` and `CommitmentDraft.is_assigned_action`.
> - A review, check-in or progress review that the notes schedule is not a commitment: its date goes to
>   `first_review_date`. It is a commitment only when the notes explicitly assign it as an action
>   (`is_assigned_action = true`, with `answers_quote` quoting the assignment).
> - `first_review_date_is_suggestion = true` when the date is not stated in the notes. Code uses `first_review_date`
>   as the default first review date only when the manager has not set one; a suggested date is shown as "AI suggestion".
> - Carried-over commitments in the draft keep their `commitment_id` and are marked as carried over; Confirm meeting
>   record moves them to the new cycle (5.2) instead of creating new rows.

`review_summary`.
- Input: team-confirmed statuses, the two answers, `KpiEvidence` (status and direction only), Q12 evidence item ids, the goal label.
- Output `ReviewSummary {text, citation_ids}`.
- It describes the three layers and contains no numbers except item ids. It may say "inconclusive". It never attributes a change to an action and gives no effectiveness score or grade.
- Fallback: none; the manager writes it.

Demo 1: `plan_check_text`, `invite_message`, `assistant_unstick`, `assistant_prep_review`, `assistant_update` (section 15).

## 8. Tools

- Model-callable tools never take `team_id` or `cycle_id`. `tools/executor.py` injects the session's and ignores any sent by the model.
- Model-callable data tools read **only `agent.db`**, through the session team's sandbox (8.3).
- Step-screen modes receive their inputs from code and call no tools in Demo 0.

### 8.1 Code-only functions

- Clock and data: `today()`, `check_min_n`, `item_stats`, `rank_items`, `decline_flags`, `level_scores`, `overall`, `percentile_band`.
- Plans and evidence: `check_plan`, `kpi_evidence`, `q12_evidence`, `evidence_values`, `schedule_reminders`.
- Text: `parse_notes_file`, `replace_names`, `validate_input`, `validate_output`, `fill_placeholders`.
- Records and limits: `confirm_record`, `build_agent_db`, `check_usage`, `compute_product_kpis`.
- Retrieval: `search(query, item_id?, level?, doc?, k)` (BM25, section 11).

`RankingResult {survey_id, rows: [{item_id, mean, percentile, r_mean, r_pct, combined}], excluded: [item_id], strength: Pick | None, opportunities: [Pick]}`.

`RankingView` = each pick with `decided_by` and `tied_with`, plus its item view with numbers as placeholders.

### 8.2 Chat tools (Orchestrator)

Only Text-to-SQL needs the model to write SQL; every other tool is code and costs no tokens.

Build order:
1. `get_item`, `list_items`, `compare`, `calculate`, `sql_sandbox`;
2. then `get_levels_overall`, `get_kpis`, `get_commitments_history`.

All nine (with `search_gallup_docs`) MUST exist at the first release.

| tool | args | returns |
| --- | --- | --- |
| get_item | item_id, year? | mean, change, percentile, respondents, ranks, picked_this_cycle (from `item_scores`) |
| list_items | year?, level?, sort_by (`change`/`percentile`/`mean`), order, limit ≤ 12 | filtered and sorted item rows |
| compare | a, b (two items, two years, or item vs its level mean) | both values; the difference is computed by `calculate` |
| get_levels_overall | year? | four level scores, overall mean and percentile, respondents, response rate |
| get_kpis | metric? | the team's KPIs by year with direction (only metrics the team has) |
| get_commitments_history | item_id?, status? | this cycle's commitments and status (`assigned` yes/no), plus Decision History (names replaced) |
| calculate | expression over numbers from earlier tool results (difference, ratio, average) | the result as a `Decimal` string |
| sql_sandbox | sql | at most 100 rows (8.3) |
| search_gallup_docs | query, item_id?, level?, doc? | at most RAG_K_CHAT passages `{chunk_id, doc, title, page_or_section, text}` |
| request_handoff | target, instruction? | `{available, page}`. In Demo 0 always `available: false`. |

### 8.3 Text-to-SQL sandbox

- **Per query**, code builds an in-memory SQLite database from `agent.db`, with the session team's rows only, in the tables of 3.4. It is opened read-only and thrown away afterwards.
- **SQL rules** (checked by code before running):
  - one statement;
  - `SELECT` only;
  - only sandbox tables and columns;
  - at most SQL_MAX_ROWS rows;
  - SQL_TIMEOUT_S timeout.
- The model receives column descriptions, never a team id.
- **On error**, the model may fix the SQL once. If it fails again, the assistant tells the manager the data couldn't be found and suggests Score record.
- **Logging**: every SQL, its row count and its time go to `agent_calls`.
