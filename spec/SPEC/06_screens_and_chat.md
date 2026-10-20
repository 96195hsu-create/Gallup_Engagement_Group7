> SPEC v1.5 (2026-10-19), section 6.1, 6.2, 6.4, 6.5, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 6. Requests and screens

### 6.1 Chat flow

1. Input guard (9.1). On a hit, reply `REFUSAL_INPUT` and stop.
2. Orchestrator `classify` → `{intent, args}`. Input: message, last CHAT_HISTORY_TURNS turns, the active cycle's step, `active_screen`, card item ids.
3. Code validates. Invalid JSON or unknown intent → `out_of_scope`. Required `item_id` missing or invalid → `CLARIFY_ITEM` (valid: Q00 to Q12). Other required arg missing or invalid → `CLARIFY_GENERIC`. Optional args that are invalid are dropped.
4. Prerequisite fails → `MISSING_PREREQ`.
5. Dispatch. Agent replies (`Answer`, `QA`, `AssistantReply`) are shown as written after the output guard; they are not fixed messages.

| intent | args | prerequisite (requirement string) | handler |
| --- | --- | --- | --- |
| explain_card | item_id | ranking exists ("set a Business Goal") | Results Analysis `explain_card` |
| screen_request | none | none | Code: `SCREEN_REQUEST_UNSUPPORTED` (no model call; views change only through the dropdowns) |
| adjust_kit | instruction | a kit draft exists ("generate a conversation kit") | Coach `adjust_kit` → new kit draft |
| why_question | item_id? | none | Code: `WHY_REDIRECT` + button to Step 2 |
| assistant_unstick | commitment_id? | ≥ 1 non-retired commitment ("confirm the meeting record") | Plan `assistant_unstick` |
| assistant_prep_review | none | same | Plan `assistant_prep_review` |
| assistant_update | none | same | Plan `assistant_update` |
| gallup_qa | question | none | Coach `gallup_qa` |
| navigate | screen: `dashboard`, `step1` to `step7`, `survey_overview`, `score_record`, `history`, `metrics` | none | Code: set `active_screen`; reply `DONE` |
| out_of_scope | none | none | Code: `OUT_OF_SCOPE` |

Comparing with other teams, splitting the team by people, predicting turnover, and scoring effectiveness are `out_of_scope`.

After a chat request that creates a new draft (`adjust_kit`), code replies `DONE` and the screen updates.

**Action Assistant side panel** (steps 5 to 7) has three buttons, dispatched by code without `classify`: "Help with a stuck commitment" (with a commitment selector) → `assistant_unstick`; "Prepare the review meeting" → `assistant_prep_review`; "Write a progress update" → `assistant_update`. Prerequisite: ≥ 1 non-retired commitment. The panel has no free-text box; typed requests go to the main chat box. Panel replies are appended to the team's `chat_turns`.

### 6.2 Shell, cycle switcher and team switcher

- Sidebar: Dashboard, Survey overview, the active cycle's seven steps grouped by phase, and Records (Score record, Decision History). A "Synthetic demo data" label on every screen. "Ask the assistant" in the top bar opens the chat panel only when asked.
- Cycle switcher ("This cycle"): lists the team's active cycles; selecting one sets `active_cycle_id`. It changes no state.
- The team switcher lists teams whose `manager_name` equals DEMO_MANAGER; in demo mode it lists every team. Hidden if there is only one. The selected team is the **session team**; every tool and query uses it. Switching teams loads that team's Favourite view (or Default), chat history and active cycles.

### 6.4 Survey overview views

- **Headline**: overall mean and change, overall percentile and band, respondents of headcount (for example "18 of 21 invited, 86%"); `SYNTHETIC_BENCHMARK_NOTE`.
- **Default view**: this cycle's three items (strength, two opportunities) with their trend across surveys; change since last year for every item with the Decline Indicator; the four need levels (`LEVELS_NOTE`); business results with change since last year (green when better, yellow when worse) and `EVIDENCE_NOTE`. "+ Add or change" swaps items and adds charts.
- **Favourite view**: the items and charts saved for this team (`team_view_prefs`).

| view | args | content |
| --- | --- | --- |
| selected_items | items (default: the cycle's three) | Each item's mean, change, percentile and trend across surveys |
| change_by_item | none | Change since the previous survey for every item, sorted, with the Decline Indicator |
| need_levels | none | Level scores, previous, change, lowest-percentile item, `LEVELS_NOTE` |
| business_results | none | The four KPIs for the results survey's year and the change since the previous year |
| cross_period_trends | item? (default overall) | Means across surveys up to the results survey |
| response_distribution | item? | Counts 1 to 5. Hidden while MIN_N_DISTRIBUTION is None or the team is below it |
| goal_kpi_trend | none | Goal KPI by available year |

- **Screen actions**: `show_view {view, item?}`, `set_items {items}`, `add_chart {view, item?}`, `save_favourite`, `reset_to_default`, `set_level_filter {level}` (Score record). Dropdowns and buttons call them in code with no model call.
- Code validates every screen action (known view and args, MIN_N, MIN_N_DISTRIBUTION) and shows `VIEW_HIDDEN` when a view is not available. For `save_favourite` / `reset_to_default`, code shows `CONFIRM_SAVE_DEFAULT` / `CONFIRM_RESET_DEFAULT`; the preference changes only when the manager clicks Save / Reset.
- **Chat**: there is no Interface Agent. A screen request in chat is classified as `screen_request` and answered with `SCREEN_REQUEST_UNSUPPORTED`; nothing on the screen changes.

### 6.5 Other screens

- **Dashboard**: "Your next step" (one sentence and one button for the most urgent active cycle); every active cycle with goal and starting value, linked item, commitments (agreed; owned by the team vs by the manager; progress) and next review date; the focus item over time, with "The next value arrives with the {year} survey" until then; "Start a new cycle".
- **Step 1 Read the results**: goal selector with the starting value; "Still open from Cycle n" carry-overs with Bring it to this meeting / Close it with a reason / Decide later; three cards (verbatim item text, mean, change, percentile and band, "why this item", optional goal context with sources, Decline badge, tie note); "Why these three?"; link to the Score record.
- **Step 2 Plan the meeting**, in order: linked items ("The team picks one in the meeting"); agenda (with minutes); questions to ask (each labelled "Gallup" with its source, or "Project-authored"); "Questions from the team" (from Step 4); "Before the meeting" Manager Self-Reflection Questions (only if a linked item is manager-driven); sourced Gallup guidance; "Last time on {item}" (code, from Decision History and carry-overs). Each item can be edited or deleted, then "Save kit edits"; "Print kit".
- **Step 3 Invite the team** (labelled "Concept · integrations are simulated"): date, start, length, place; free/busy count; invitation draft ("AI draft. No scores in the email."); Send; reply counts; "Remind" for people who have not replied.
- **Step 4 Gather input** (labelled as above): open the form, settings, "Preview what the team sees"; response count and closing time; vote counts; questions in random order with no names or times, or `FORM_HIDDEN`; "Add to the meeting kit".
- **Step 5 Record what was agreed**: meeting date (default `today()`), notes (type, paste or upload), "Organize notes"; key points and "What the team said · word for word"; commitments table (item, action, owner, due date, the quote it answers) in `st.data_editor`; plan check (flag texts); first review date (default meeting date + REVIEW_DEFAULT_DAYS); "Save draft", "Confirm meeting record". Action Assistant side panel.
- **Step 6 Track actions**: progress ("1 of 3 done · 1 in progress") and days to the review; Not started / In progress / Done per commitment; reminder settings and the next reminder; the line "Shows what was done, not whether it worked. The team confirms each status at the review."; "Open the review". Action Assistant side panel.
- **Step 7 Review and decide**: linked item; statuses with "Tracked" and "Team confirms" columns (Done / Partly / Not done); the two questions "Did we do what we said?" and "Did it make a difference?" (free text, "Source: the team's own words"); three layers side by side (what we did; what the team noticed; goal KPI and item before/after or `NEXT_ANNUAL_UPDATE`), `EVIDENCE_NOTE` next to every number; summary for the record (AI draft); "Save draft", "Confirm review"; then Keep going, Adjust the plan, New focus, Change goal. Action Assistant side panel.
- **Score record**: every Q12 number and business result for every survey year, by need level (`level_filter`), with percentiles; Download CSV; "How these numbers are made".
- **Decision History**: the session team's cycles (newest first) with a timeline, goal, team meeting, record versions, what the team said at the start, commitments, reviews and decisions; "Show versions" and "Edit confirmed record" on current meeting and review versions.
- **Metrics**: `compute_product_kpis()`, "Simulated demo data".
