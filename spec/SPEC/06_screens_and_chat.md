> SPEC v1.3, section 6.1, 6.2, 6.4, 6.5. Cut from the single SPEC.md on 2026-10-19 without changing a word; index: [README.md](README.md).

## 6. Requests and screens

### 6.1 Chat flow

1. Input guard (9.1). On a hit, reply `REFUSAL_INPUT` and stop.
2. Orchestrator `classify` → `{intent, args}`. Input: message, last CHAT_HISTORY_TURNS turns, `cycles.step`, `active_screen`, card item ids.
3. Code validates. Invalid JSON or unknown intent → `out_of_scope`. Required `item_id` missing or invalid → `CLARIFY_ITEM` (valid: Q00 to Q12). Other required arg missing or invalid → `CLARIFY_GENERIC`. Optional args that are invalid are dropped.
4. Prerequisite fails → `MISSING_PREREQ`.
5. Dispatch. Agent replies (`Answer`, `QA`, `AssistantReply`) are shown as written after the output guard; they are not fixed messages.

| intent | args | prerequisite (requirement string) | handler |
| --- | --- | --- | --- |
| explain_card | item_id | ranking exists ("set a Business Goal") | Results Analysis `explain_card` |
| screen_request | none | none | Interface Agent `screen_action`, then code (6.4) |
| adjust_kit | instruction | a kit draft exists ("generate a conversation kit") | Coach `adjust_kit` → new kit draft |
| why_question | item_id? | none | Code: `WHY_REDIRECT` + button to screen 2 |
| assistant_unstick | commitment_id? | ≥ 1 non-retired commitment ("confirm the meeting record") | Plan `assistant_unstick` |
| assistant_prep_review | none | same | Plan `assistant_prep_review` |
| assistant_update | none | same | Plan `assistant_update` |
| gallup_qa | question | none | Coach `gallup_qa` |
| navigate | screen: 1, 2, 3, 4, `history`, `metrics` | none | Code: set `active_screen`; reply `DONE` |
| out_of_scope | none | none | Code: `OUT_OF_SCOPE` |

Comparing with other teams, splitting the team by people, predicting turnover, and scoring effectiveness are `out_of_scope`.

After a chat request that creates a new draft (`adjust_kit`) or executes a screen action, code replies `DONE` and the screen updates.

**Action Assistant side panel** (screens 3 and 4) has three buttons, dispatched by code without `classify`: "Help with a stuck commitment" (with a commitment selector) → `assistant_unstick`; "Prepare the review meeting" → `assistant_prep_review`; "Write a progress update" → `assistant_update`. Prerequisite: ≥ 1 non-retired commitment. The panel has no free-text box; typed requests go to the main chat box. Panel replies are appended to the team's `chat_turns`.

### 6.2 Header and team switcher

- Header: team switcher, Decision History entry point, step progress.
- The team switcher lists teams whose `manager_name` equals DEMO_MANAGER; hidden if there is only one. The selected team is the **session team**; every tool and query uses it. Switching teams loads that team's saved default view (or the system default) and chat history.

### 6.4 Screen 1 views and the Interface Agent

- **Fixed area** (at step 0: goal bar and full results table only): goal bar; overall results (mean, percentile, change); three cards (mean, percentile, change, "why this item", optional goal context with sources, Decline badge, tie note); full results table (Q00 to Q12: mean, previous, change, percentile, n, Decline badge) with `level_filter` (`all`/`basic`/`individual`/`teamwork`/`growth`); `SYNTHETIC_BENCHMARK_NOTE`; `NEW_SURVEY_NOTICE` when applicable.
- **Configurable area**: one open view; up to two pins.

| view | args | content |
| --- | --- | --- |
| cross_period_trends | item? (default all) | Item means across surveys up to the ranking survey |
| need_levels | none | Level scores, previous, change, lowest-percentile item, `LEVELS_NOTE` |
| response_distribution | item? | Counts 1 to 5. Hidden while MIN_N_DISTRIBUTION is None or the team is below it |
| goal_kpi_trend | none | Goal KPI by available quarter |

- **Screen actions**: `show_view {view, item?}`, `set_level_filter {level}`, `pin {view, item?}`, `unpin {view, item?}`, `save_team_default`, `reset_to_system_default`. A pin is identified by (view, item). Dropdowns and buttons call them in code with no model call.
- **Chat**: the Interface Agent returns one `ScreenAction` or `unsupported`. Code validates (known view and args, at most 2 pins, MIN_N, MIN_N_DISTRIBUTION) and executes `show_view`, `set_level_filter`, `pin`, `unpin` immediately, replying `DONE`; it replies `VIEW_HIDDEN` or `SCREEN_REQUEST_UNSUPPORTED` when invalid. For `save_team_default` / `reset_to_system_default`, code shows `CONFIRM_SAVE_DEFAULT` / `CONFIRM_RESET_DEFAULT`; the preference changes only when the manager clicks Save / Reset.
- System default: no open view, no pins, `level_filter = all`.

### 6.5 Other screens

2. **Conversation Kit**, in order: focus-item selector; agenda (with minutes); Manager Self-Reflection Questions (only if a focus item is manager-driven); Questions to Explore (each labelled "Gallup" with its source, or "Project-authored"); sourced Gallup guidance (quotes, and "AI summary" items with sources); past actions and reviews (code, from Decision History). Each item can be edited or deleted, then "Save kit edits". Chat beside it.
3. **After the Meeting**: meeting date (default `today()`), notes box, "Organize notes", the team's reasons (each with its quote, profanity masked), chosen items, commitments table (action, owner, due date, status) in `st.data_editor`, plan check (flag texts), first review date (default meeting date + REVIEW_DEFAULT_DAYS), "Save meeting draft", "Confirm meeting record". Action Assistant side panel.
4. **Review**: next review date with "Reschedule review"; held date; per-commitment status; the two questions "Did we do what we said?" and "Did it make a difference?"; three layers of evidence side by side (execution; team feedback; available quantitative indicators: goal KPI before/after or `NEXT_QUARTERLY_UPDATE`, plus Q12 results of the chosen items when Q12 evidence exists), `EVIDENCE_NOTE` next to every number; review summary; "Save review draft", "Draft review summary", "Confirm review"; after confirmation the four options Keep going, Adjust the plan, New focus, Change goal. Action Assistant side panel.
- **Decision History**: the session team's records by cycle, each with its version history and "Edit confirmed record" on current meeting and review versions.
- **Metrics**: `compute_product_kpis()`, "Simulated demo data".

