> SPEC v1.3, section 6.1, 6.2, 6.4, 6.5. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

## 6. Requests and screens

### 6.1 Chat flow

When the manager sends a chat message, the app handles it in these steps.

1. The input guard checks the message first (9.1). If it catches something, the app replies `REFUSAL_INPUT` and stops.
2. The Orchestrator agent works out what the manager is asking for. Its `classify` call returns `{intent, args}`: the kind of request and its details. It sees the message, the last CHAT_HISTORY_TURNS turns of chat, the current step (`cycles.step`), the screen in view (`active_screen`) and the item ids on the cards.
3. Code checks that answer. If it is not valid JSON or names an unknown intent, the request is treated as `out_of_scope`. If a required `item_id` is missing or not valid, the app replies `CLARIFY_ITEM` (valid ids are Q00 to Q12). If any other required detail is missing or not valid, it replies `CLARIFY_GENERIC`. An optional detail that is not valid is dropped.
4. If the request's prerequisite (see the table) is not met, the app replies `MISSING_PREREQ`.
5. Code passes the request to its handler. Replies written by an agent (`Answer`, `QA`, `AssistantReply`) go through the output guard and are then shown as written. They are not fixed messages.

Each kind of request (intent), its details (args), what must already be true (prerequisite) and who handles it:

| intent | args | prerequisite (requirement string) | handler |
| --- | --- | --- | --- |
| explain_card | item_id | ranking exists ("set a Business Goal") | Results Analysis `explain_card` |
| screen_request | none | none | Interface Agent `screen_action`, then code (6.4) |
| adjust_kit | instruction | a kit draft exists ("generate a conversation kit") | Coach `adjust_kit` → new kit draft |
| why_question | item_id? | none | Code replies `WHY_REDIRECT` with a button to screen 2 |
| assistant_unstick | commitment_id? | ≥ 1 non-retired commitment ("confirm the meeting record") | Plan `assistant_unstick` |
| assistant_prep_review | none | same | Plan `assistant_prep_review` |
| assistant_update | none | same | Plan `assistant_update` |
| gallup_qa | question | none | Coach `gallup_qa` |
| navigate | screen: 1, 2, 3, 4, `history`, `metrics` | none | Code sets `active_screen` and replies `DONE` |
| out_of_scope | none | none | Code replies `OUT_OF_SCOPE` |

Requests to compare with other teams, split the team by people, predict turnover or score effectiveness are `out_of_scope`.

When a chat request creates a new draft (`adjust_kit`) or carries out a screen action, code replies `DONE` and the screen updates.

**Action Assistant side panel.** Screens 3 and 4 have a side panel with three buttons. Code runs each one directly, with no `classify` step:

- "Help with a stuck commitment", with a selector to pick the commitment, runs `assistant_unstick`.
- "Prepare the review meeting" runs `assistant_prep_review`.
- "Write a progress update" runs `assistant_update`.

The buttons need at least one commitment that is not retired (≥ 1 non-retired commitment). The panel has no box for typing; typed requests go to the main chat box. The panel's replies are added to the team's `chat_turns`.

### 6.2 Header and team switcher

- The header shows the team switcher, a way into Decision History, and the step progress.
- The team switcher lists the teams whose `manager_name` equals DEMO_MANAGER. It is hidden if there is only one. The team the manager picks is the **session team**, and every tool and query uses it. Switching teams loads that team's saved default view (or the system default) and its chat history.

### 6.4 Screen 1 views and the Interface Agent

Screen 1 has a fixed area and a configurable area.

- **Fixed area.** At step 0 it shows only the goal bar and the full results table. Otherwise it shows:
  - the goal bar
  - the overall results: mean, percentile, change
  - three cards, with mean, percentile, change, "why this item", optional goal context with sources, the Decline badge and the tie note
  - the full results table for Q00 to Q12 (mean, previous, change, percentile, n, Decline badge). The manager can filter it by need level with `level_filter` (`all`/`basic`/`individual`/`teamwork`/`growth`).
  - `SYNTHETIC_BENCHMARK_NOTE`
  - `NEW_SURVEY_NOTICE`, when it applies
- **Configurable area.** One view can be open, plus up to two pinned views.

| view | args | content |
| --- | --- | --- |
| cross_period_trends | item? (default all) | Item means across surveys, up to the ranking survey |
| need_levels | none | Score for each level, with previous, change, the lowest-percentile item and `LEVELS_NOTE` |
| response_distribution | item? | How many answers fell on each value, 1 to 5. Hidden while MIN_N_DISTRIBUTION is None or the team is below it |
| goal_kpi_trend | none | The goal KPI for each quarter that has data |

- **Screen actions.** The manager can change screen 1 with these actions: `show_view {view, item?}`, `set_level_filter {level}`, `pin {view, item?}`, `unpin {view, item?}`, `save_team_default`, `reset_to_system_default`. A pin is identified by its view and item together (view, item). The dropdowns and buttons run these actions in code, with no model call.
- **Chat.** The manager can also ask for a screen change in chat. The Interface Agent returns one `ScreenAction` or `unsupported`. Code then checks it: the view and its details must be known, there can be at most 2 pins, and MIN_N and MIN_N_DISTRIBUTION apply. A valid `show_view`, `set_level_filter`, `pin` or `unpin` runs at once, and code replies `DONE`. An invalid one gets `VIEW_HIDDEN` or `SCREEN_REQUEST_UNSUPPORTED`. For `save_team_default` or `reset_to_system_default`, code first asks for confirmation with `CONFIRM_SAVE_DEFAULT` or `CONFIRM_RESET_DEFAULT`. The saved preference changes only when the manager clicks Save or Reset.
- The system default has no open view, no pins, and `level_filter = all`.

### 6.5 Other screens

2. **Conversation Kit.** The screen shows, in this order:
   - a selector for the focus items
   - the agenda, with minutes
   - Manager Self-Reflection Questions, only if a focus item is manager-driven
   - Questions to Explore, each labelled either "Gallup" with its source or "Project-authored"
   - Gallup guidance with sources: quotes, and "AI summary" items with their sources
   - past actions and reviews, filled in by code from Decision History

   The manager can edit or delete each item, then click "Save kit edits". The chat sits beside the kit.
3. **After the Meeting.** The screen shows:
   - the meeting date (default `today()`)
   - a notes box and an "Organize notes" button
   - the team's reasons, each with its quote, with profanity masked
   - the chosen items
   - the commitments table (action, owner, due date, status) in `st.data_editor`
   - the plan check, which shows the flag texts
   - the first review date (default: the meeting date + REVIEW_DEFAULT_DAYS)
   - the "Save meeting draft" and "Confirm meeting record" buttons
   - the Action Assistant side panel
4. **Review.** The screen shows:
   - the next review date, with a "Reschedule review" button
   - the date the review was held
   - the status of each commitment
   - the two questions "Did we do what we said?" and "Did it make a difference?"
   - three layers of evidence side by side: execution, team feedback, and the quantitative indicators available. The indicators are the goal KPI before and after (or `NEXT_QUARTERLY_UPDATE`), plus the Q12 results of the chosen items when Q12 evidence exists. `EVIDENCE_NOTE` sits next to every number.
   - the review summary
   - the "Save review draft", "Draft review summary" and "Confirm review" buttons
   - once the review is confirmed, four options: Keep going, Adjust the plan, New focus, Change goal
   - the Action Assistant side panel
- **Decision History** lists the session team's records by cycle. Each record shows its version history. The current version of a meeting record or a review has an "Edit confirmed record" button.
- **Metrics** shows `compute_product_kpis()` and the text "Simulated demo data".
