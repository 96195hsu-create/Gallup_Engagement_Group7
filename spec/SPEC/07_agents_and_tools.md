> SPEC v1.3, section 7–8. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

## 7. Agents

The app has exactly five agents: Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up, Interface. Each agent is a module in `agents/`. Each agent mode has its own prompt file, `prompts/<agent>/<mode>.md`, and the first line of that file is `version: <n>`. Every prompt starts with the shared rules in `prompts/shared_rules.md`. Agents never call each other and never write data. Every agent output is JSON, and code checks it against the mode's Pydantic model.

The prose rules in 9.2 apply only to the prose fields, which are typed `Prose = str`. The prose fields are `Card.why`, `Card.goal_context`, `Card.past_actions_summary`, `Answer.text`, `Kit.goal_framing`, `AgendaItem.title`, `AgendaItem.purpose`, `KitQuestion.text` when `source = project`, `Guidance.text` when `kind = summary`, `QA.answer`, `PlanCheckText.message`, `PlanCheckText.suggestions`, `ReviewSummary.text`, `AssistantReply.text` and `AssistantReply.options_for_team`. These are not prose: ids, citation ids, enums, args, dates, integers, `Reason.quote`, `CommitmentDraft.text`, `CommitmentDraft.owner_name`, `KitQuestion.text` when `source = gallup`, and `Guidance.text` when `kind = quote`.

Every mode's top-level output model has a list of cited sources, `citation_ids: [str]`, which may be empty. Some nested objects (`Card`, `KitQuestion`, `Guidance`) also have their own citation lists, named below. `AgendaItem` has none.

### 7.1 Orchestrator
- `classify` works out what the manager is asking for and returns `Intent {intent, args}`. It uses no tools. Code only checks the schema and the enum values.
- Some actions need an agent but skip the classify call: Set goal, Change goal, Generate kit, Organize notes, Draft review summary, Regenerate, New focus. Code dispatches these directly.

### 7.2 Results Analysis Agent
- `card_rationales` writes the text on each picked item's card. Input: `RankingView` (8.3), the current goal label, retrieved chunks (for each pick, `search(query=<item text>, item_id=<id>, k=3)`), and the Decision History entries for the picks. Output: `Cards {cards: [Card], citation_ids}`, with one card per pick. Each card's `item_id` and `role` match the ranking. `Card {item_id, role: "strength"|"opportunity", why, goal_context | None, goal_context_citation_ids, past_actions_summary | None}`.
  - `why` explains how the ranking was decided (ranks, ties, the Q01 to Q06 rule). It never explains why a score moved.
  - `goal_context` links the item to the goal only if a retrieved chunk supports the link, and it must cite that chunk. Otherwise it is null. It never questions the ranking.
- `explain_card` answers the manager's question about one item. Input: the question, the item_id, the chat history, and views of that item. Output: `Answer {text, citation_ids}`. Tools: `get_item_view`, `get_level_view`, `get_goal_view`, `get_q12_item`, `read_decision_history`, `search_gallup_docs`.
- Fallback: `CARD_FALLBACK` is used as `why`, with no goal context. For `Answer`, the fallback is `MODEL_UNAVAILABLE`.

### 7.3 Conversation Coach
- `generate_kit` writes the kit for the team conversation. Code first retrieves chunks. For each focus item it runs `search(query=<item text>, item_id=<id>, k=5)`; if that returns fewer than 2 chunks, it runs `search(query=<item text> + " " + <level name>, k=5)` instead. It also runs `search(query="state of the team conversation agenda", doc="d03_outline", k=3)`. Input: the goal label, the focus items with manager_driven, the chunks, and the total minutes. Output: `Kit {goal_framing | None, goal_framing_citation_ids, agenda: [AgendaItem{title, minutes: int, purpose}], self_reflection: [KitQuestion], questions_to_explore: [KitQuestion], guidance: [Guidance], citation_ids}`.
  - `KitQuestion {item_id | None, text, source: "gallup"|"project", citation_ids}`. For a `gallup` question, `text` is copied word for word from one cited chunk (an exact substring), and that chunk is cited. A `project` question is shown as "Project-authored". It must not mention Gallup. It must be an open question that names no possible cause (rule 9.2.8).
  - `Guidance {text, kind: "quote"|"summary", citation_ids}`. A `quote` is an exact substring of a cited chunk. A `summary` is shown as "AI summary" and has at least one citation.
  - `self_reflection` is non-empty exactly when a focus item is manager-driven (Q04, Q05, Q06, Q11). Otherwise it is empty.
  - `goal_framing` is null unless it cites a retrieved chunk.
  - The kit has no field for possible causes. Code adds the past actions.
  - After the guard, code fixes the agenda minutes. If the sum is not equal to the total, code scales each item by total/sum and rounds down, gives each item at least 1 minute, then hands out the remaining minutes one at a time to the items with the largest fractional parts. On a tie, the earlier item goes first.
- `adjust_kit` changes the kit. Input: the current kit draft, the instruction, and the chunks the kit cites. Output: a `Kit`, which becomes a new kit draft.
- `gallup_qa` answers a question from the Gallup documents. Code retrieves `search(query=question, k=5)`, and the model may also call `search_gallup_docs`. Output: `QA {answer, citation_ids, found}`. If `found = false`, the reply is `NOT_IN_DOCS`.
- Fallback for `generate_kit` / `adjust_kit`: a template kit (`source = fallback`). Its agenda is "Goal and purpose" 5 minutes, "What's working (strength)" 5, "Opportunities" 15, "Commitments and next review" 5, scaled to the total as above. It has no self-reflection or questions unless the manager adds them, and no guidance. Fallback for `gallup_qa`: `MODEL_UNAVAILABLE`.

### 7.4 Plan & Follow-up Agent
- `extract_notes` pulls the reasons, chosen items and new commitments out of the meeting notes. Input: the meeting date, and the notes inside `<notes>…</notes>`. Carried-over commitments are never sent to the model; code adds them to the draft (see below). Output: `MeetingDraft {reasons: [Reason{quote}], chosen_items: [item_id], commitments: [CommitmentDraft{text, owner_name, due_date | None}]}`. Each `quote` is an exact substring of the notes. Relative dates such as "next Friday" are worked out from the meeting date. It adds no reasons or commitments that are not in the notes. **Code builds the meeting draft**: first the carried-over commitments, then the model's new commitments (with no `commitment_id`). After Adjust the plan, the carried-over commitments are the current non-retired commitments, and each keeps its `commitment_id` and status. Fallback: only the carried-over commitments, which the manager edits.
- `plan_check_text` explains the plan check in words. Input: `PlanCheck` and the Five Signs chunks (`search(query="team owns the plan", doc="d04_five_signs", k=5)`). Output: `PlanCheckText {message, suggestions, citation_ids}`. It explains only the flags that code found. Fallback: the `PLAN_FLAG_*` / `PLAN_OK` texts.
- `review_summary` writes the review summary. Input: the statuses, the answers, `KpiEvidence` (status and direction only), the Q12 evidence item ids, and the goal label. Output: `ReviewSummary {text, citation_ids}`. The summary describes the three layers. It contains no numbers except item ids. It may say the outcome is "inconclusive". It never says an action caused a change, and it gives no effectiveness score. Style example: "The team completed this action and says communication improved. The KPI also moved in a better direction over the same period, but the system cannot attribute this change to the action." Fallback: `summary_text = None`.
- `assistant_unstick`, `assistant_prep_review`, `assistant_update`. Input: the chat history, the non-retired commitments, and the next review date. Output: `AssistantReply {text, options_for_team, citation_ids}`. Its ideas are options for the manager to take back to the team, never a new commitment. Tools: `get_commitments`, `get_goal_view`, `read_decision_history`, `search_gallup_docs`. Fallback: `MODEL_UNAVAILABLE`.

### 7.5 Interface Agent
- `screen_action` turns a chat request into one screen action. Input: the message, the chat history, the current view state (open view, pins, level filter), the supported actions and views (6.4), and the valid item ids. Output: `ScreenAction {action: "show_view"|"set_level_filter"|"pin"|"unpin"|"save_team_default"|"reset_to_system_default"|"unsupported", view?, item?, level?}`. It uses no tools. Fallback: `SCREEN_REQUEST_UNSUPPORTED`.

## 8. Tools

- Model-callable tools (`tools/model_tools.py`) are the tools an agent may ask code to run. They never take `team_id` or `cycle_id`. `tools/executor.py` fills in the session's values and ignores any the model sends.
- **Model-callable tools never return raw statistics.** They return placeholders and qualitative facts.

### 8.1 Code-only functions
Only code calls these functions; no model can call them: `today()`, `check_min_n`, `item_stats`, `rank_items`, `decline_flags`, `level_scores`, `overall`, `percentile_lookup`, `percentile_band`, `is_manager`, `check_plan`, `kpi_evidence`, `q12_evidence`, `validate_input`, `validate_output`, `fill_placeholders`, `confirm_record`, `edit_record`, `execute_screen_action`, `compute_product_kpis`.

The ranking result has this shape: `RankingResult {survey_id, rows: [{item_id, mean, percentile, r_mean, r_pct, combined}], excluded: [item_id], strength: Pick | None, opportunities: [Pick]}`.

### 8.2 Model-callable tools

| tool | args | returns |
| --- | --- | --- |
| get_item_view | item_id | `{item_id, text, level, manager_driven, mean, prev_mean, change, percentile, band, direction, decline_flag, r_mean, r_pct, combined}` for the results survey (4.9). `mean`, `prev_mean`, `change` and `percentile` are placeholder strings, for example `"{{Q02.mean}}"`. `band` is the band label. `prev_mean`, `change` and `direction` are null when there is no valid previous survey. `direction` is "up", "down" or "flat" (flat means the change displays as 0.00). Rank fields are numbers, or null for Q00 and for excluded items. |
| get_level_view | level | `{level, items, mean, prev_mean, change, direction, lowest_percentile_item}`, with placeholders such as `"{{basic.mean}}"`. |
| get_goal_view | none | `{label, better, baseline: "{{GOAL.baseline}}", latest: "{{GOAL.latest}}" | null, latest_status}`. Here `latest` is the latest quarter available on `today()` after the goal's baseline quarter. If there is none, `latest` is null and the status is `next_quarterly_update`. The view is null before a goal is set. |
| get_q12_item | item_id | the item text word for word, its level, and manager_driven |
| read_decision_history | item_id? | a list of `HistoryEntry` (3.3) |
| search_gallup_docs | query, item_id?, level?, doc? | `[{chunk_id, doc, title, publisher, page_or_section, text}]` |
| get_commitments | status? | the non-retired commitments of the active cycle: `{commitment_id, text, owner_name, due_date, status}` |

`RankingView` is each pick with its `decided_by` and `tied_with`, plus the `get_item_view` result for that pick.
