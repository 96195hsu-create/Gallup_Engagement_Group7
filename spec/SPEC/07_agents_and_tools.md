> SPEC v1.5 (2026-10-19), section 7, 8, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 7. Agents

Exactly four agents: Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up. (The Interface Agent was removed in 1.5; view changes are code only.) Each is a module in `agents/`. Each mode has a prompt file `prompts/<agent>/<mode>.md` whose first line is `version: <n>`; every prompt starts with `prompts/shared_rules.md`. Agents never call each other and never write data. Every output is JSON validated by the mode's Pydantic model.

**Prose fields** (typed `Prose = str`; the prose rules in 9.2 apply only to them): `Invite.subject`, `Invite.body`, `FormTheme.title`, `MeetingDraft.key_points`, `Card.why`, `Card.goal_context`, `Card.past_actions_summary`, `Answer.text`, `Kit.goal_framing`, `AgendaItem.title`, `AgendaItem.purpose`, `KitQuestion.text` when `source = project`, `Guidance.text` when `kind = summary`, `QA.answer`, `PlanCheckText.message`, `PlanCheckText.suggestions`, `ReviewSummary.text`, `AssistantReply.text`, `AssistantReply.options_for_team`. Not prose: ids, citation ids, enums, args, dates, integers, `Reason.quote`, `CommitmentDraft.text`, `CommitmentDraft.owner_name`, `KitQuestion.text` when `source = gallup`, `Guidance.text` when `kind = quote`.

Every mode's **top-level output model** has `citation_ids: [str]` (may be empty). Some nested objects (`Card`, `KitQuestion`, `Guidance`) also have their own citation lists, named below. `AgendaItem` has none.

### 7.1 Orchestrator
- `classify` → `Intent {intent, args}`. No tools; schema and enum validation only.
- Actions that need an agent (Start a new cycle, Set goal, Change goal, Generate kit, Send invitation, Open pre-meeting form, Organize notes, Draft review summary, Regenerate, New focus) are dispatched by code without a classify call.

### 7.2 Results Analysis Agent
- `card_rationales`. Input: `RankingView` (8.3), the current goal label, chunks (per pick `search(query=<item text>, item_id=<id>, k=3)`), Decision History entries for the picks. Output `Cards {cards: [Card], citation_ids}`: one card per pick, `item_id` and `role` equal to the ranking. `Card {item_id, role: "strength"|"opportunity", why, goal_context | None, goal_context_citation_ids, past_actions_summary | None}`.
  - `why` explains the ranking basis (ranks, ties, Q01 to Q06 rule), never why a score moved.
  - `goal_context` links the item to the goal only if a retrieved chunk supports it, and MUST cite it; otherwise null. It never questions the ranking.
- `explain_card`. Input: question, item_id, chat history, views of that item. Output `Answer {text, citation_ids}`. Tools: `get_item_view`, `get_level_view`, `get_goal_view`, `get_q12_item`, `read_decision_history`, `search_gallup_docs`.
- Fallback: `CARD_FALLBACK` as `why`, no goal context; `Answer` → `MODEL_UNAVAILABLE`.

### 7.3 Conversation Coach
- `generate_kit`. Code retrieves: per focus item `search(query=<item text>, item_id=<id>, k=5)`, or, if that returns fewer than 2 chunks, `search(query=<item text> + " " + <level name>, k=5)`; plus `search(query="state of the team conversation agenda", doc="d03_outline", k=3)`. Input: goal label, linked items with manager_driven, chunks, total minutes. Code adds "Last time on {item}" (Decision History and carry-overs brought) and "Questions from the team" (form questions the manager added, verbatim, labelled "From the team"). Output `Kit {goal_framing | None, goal_framing_citation_ids, agenda: [AgendaItem{title, minutes: int, purpose}], self_reflection: [KitQuestion], questions_to_explore: [KitQuestion], guidance: [Guidance], citation_ids}`.
  - `KitQuestion {item_id | None, text, source: "gallup"|"project", citation_ids}`. `gallup` → `text` is an exact substring of one cited chunk, and that chunk is cited. `project` → shown "Project-authored"; MUST NOT mention Gallup; MUST be an open question that names no possible cause (rule 9.2.8).
  - `Guidance {text, kind: "quote"|"summary", citation_ids}`: `quote` = exact substring of a cited chunk; `summary` = shown "AI summary", at least one citation.
  - `self_reflection` non-empty iff a focus item is manager-driven (Q04, Q05, Q06, Q11).
  - `goal_framing` null unless it cites a retrieved chunk.
  - No field exists for possible causes. Past actions are added by code.
  - After the guard, code fixes agenda minutes: if the sum ≠ total, scale each by total/sum, floor, give each at least 1, then hand out the remaining minutes one at a time to the items with the largest fractional parts (ties: earlier item).
- `adjust_kit`. Input: current kit draft, instruction, the chunks it cites. Output `Kit` → new kit draft.
- `form_themes`. Input: the form questions (verbatim, in random order), only when response_count ≥ FORM_MIN_N. Output `FormThemes {themes: [FormTheme{title, question_indexes: [int]}], citation_ids}`. MUST NOT guess who wrote a question and MUST NOT infer causes. Fallback: no themes; the questions are listed as they are.
- `gallup_qa`. Code retrieves `search(query=question, k=5)`; the model may call `search_gallup_docs`. Output `QA {answer, citation_ids, found}`; `found = false` → `NOT_IN_DOCS`.
- Fallback for `generate_kit` / `adjust_kit`: a template kit (`source = fallback`): agenda "Goal and purpose" 5, "What's working (strength)" 5, "Opportunities" 15, "Commitments and next review" 5 (scaled to the total as above); no self-reflection or questions unless the manager adds them; no guidance. `gallup_qa` → `MODEL_UNAVAILABLE`.

### 7.4 Plan & Follow-up Agent
- `invite_message`. Input: meeting date, start time, length, place, linked item ids, goal label. Output `Invite {subject, body, citation_ids}`. No survey numbers (only the meeting date, time and length may appear). Fallback: a template invitation.
- `extract_notes`. Input: meeting date and notes inside `<notes>…</notes>` (uploaded files are converted to text by code). (Carried-over commitments are never sent to the model; code adds them to the draft, see below.) Output `MeetingDraft {key_points: [Prose], reasons: [Reason{quote}], chosen_item: item_id | None, commitments: [CommitmentDraft{text, owner_name, due_date | None, item_id, answers_quote | None}]}`. Each `answers_quote` is an exact substring of the notes. Each `quote` is an exact substring of the notes. Relative dates ("next Friday") are resolved from the meeting date. It adds no reasons or commitments that are not in the notes. **Code builds the meeting draft** as: the carried-over commitments (after Adjust the plan: the current non-retired commitments, each keeping its `commitment_id` and status) followed by the model's new commitments (no `commitment_id`). Fallback: the carried-over commitments only, which the manager edits.
- `plan_check_text`. Input: `PlanCheck`, Five Signs chunks (`search(query="team owns the plan", doc="d04_five_signs", k=5)`). Output `PlanCheckText {message, suggestions, citation_ids}`. Explains only the flags code found. Fallback: the `PLAN_FLAG_*` / `PLAN_OK` texts.
- `review_summary`. Input: team-confirmed statuses, answers, `KpiEvidence` (status and direction only), Q12 evidence item ids, goal label. Output `ReviewSummary {text, citation_ids}`. Describes the three layers; contains no numbers except item ids; may say the outcome is "inconclusive"; never attributes a change to an action; no effectiveness score. Style example: "The team completed this action and says communication improved. The KPI also moved in a better direction over the same period, but the system cannot attribute this change to the action." Fallback: `summary_text = None`.
- `assistant_unstick`, `assistant_prep_review`, `assistant_update`. Input: chat history, non-retired commitments, next review date. Output `AssistantReply {text, options_for_team, citation_ids}`. Ideas are options to take back to the team; never a new commitment. Tools: `get_commitments`, `get_goal_view`, `read_decision_history`, `search_gallup_docs`. Fallback: `MODEL_UNAVAILABLE`.

## 8. Tools

- Model-callable tools (`tools/model_tools.py`) never take `team_id` or `cycle_id`; `tools/executor.py` injects the session's and ignores any sent by the model.
- **Model-callable tools never return raw statistics**; they return placeholders and qualitative facts.

### 8.1 Code-only functions
`today()`, `check_min_n`, `item_stats`, `rank_items`, `decline_flags`, `level_scores`, `overall`, `percentile_lookup`, `percentile_band`, `is_manager`, `check_plan`, `kpi_evidence`, `q12_evidence`, `validate_input`, `validate_output`, `fill_placeholders`, `confirm_record`, `edit_record`, `execute_screen_action`, `compute_product_kpis`.

`RankingResult {survey_id, rows: [{item_id, mean, percentile, r_mean, r_pct, combined}], excluded: [item_id], strength: Pick | None, opportunities: [Pick]}`.

### 8.2 Model-callable tools

| tool | args | returns |
| --- | --- | --- |
| get_item_view | item_id | `{item_id, text, level, manager_driven, mean, prev_mean, change, percentile, band, direction, decline_flag, r_mean, r_pct, combined}` for the results survey (4.9). `mean`, `prev_mean`, `change`, `percentile` are placeholder strings, for example `"{{Q02.mean}}"`. `band` is the label. `prev_mean`, `change`, `direction` are null without a valid previous survey. `direction` = "up"/"down"/"flat" (flat = displayed 0.00). Rank fields are numbers; null for Q00 and excluded items. |
| get_level_view | level | `{level, items, mean, prev_mean, change, direction, lowest_percentile_item}` with placeholders such as `"{{basic.mean}}"`. |
| get_goal_view | none | `{label, better, baseline: "{{GOAL.baseline}}", latest: "{{GOAL.latest}}" | null, latest_status}` where `latest` = the latest business year available on `today()` after the goal's baseline year; null and `next_annual_update` if none. Null before a goal is set. |
| get_q12_item | item_id | verbatim text, level, manager_driven |
| read_decision_history | item_id? | `HistoryEntry` list (3.3) |
| search_gallup_docs | query, item_id?, level?, doc? | `[{chunk_id, doc, title, publisher, page_or_section, text}]` |
| get_commitments | status? | non-retired commitments of the active cycle: `{commitment_id, text, owner_name, due_date, status}` |

`RankingView` = each pick with `decided_by` and `tied_with`, plus `get_item_view` for it.
