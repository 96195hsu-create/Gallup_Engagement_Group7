> SPEC v1.7 (2026-10-22), section 6 Requests and screens: 6.1–6.3, 6.5, 6.6 (6.4 is in 06_messages.md). Verbatim team text; do not reword.

## 6. Requests and screens

### 6.1 Chat ("Ask")

Every page has an **"Ask"** button at the top right that opens the chat side panel. Header: `ASK_HEADER`. Suggested questions use the team's actual items, for example "Tell me about Q02", "Why did Q02 drop?", "Open the conversation kit".

The Action Assistant is not a separate panel: its requests are made in this chat (Demo 1).

The chat is a free conversation about the session team. The manager can ask follow-ups, rephrase and ask for comparisons. The Orchestrator answers by itself or asks code to hand off (7.1). It never moves a step and never writes a record.

**One message:**

1. **Usage limit** (10). Over the limit → `USAGE_LIMIT_HOURLY` or `USAGE_LIMIT_DAILY`. The rest of the app keeps working.
2. **Input check** (9.1).
   - Text that tries to make the AI ignore its rules, change role or reveal settings → `REFUSAL_INPUT`, never sent to the model.
   - Ordinary instructions ("ignore Q02, talk about Q07 first") are answered normally.
3. **Names.** Code replaces every name from the team member list with "Team member". `chat_turns` stores the replaced text.
4. **Context sent to the model:**
   - the message;
   - the last CHAT_HISTORY_TURNS turns;
   - the current step and page;
   - this cycle's items and focus items;
   - the tool list (8.2) with sandbox table descriptions (no team id).
5. **The model decides** what to do: answer, ask one clarifying question, call tools, or call `request_handoff`.
   - It may call another tool after seeing results, up to CHAT_MAX_TOOL_CALLS per message (retrieval counts).
   - The model never does arithmetic; it calls `calculate`.
6. **Code runs each tool**, injects the team id itself and returns only the needed fields.
7. **Answer:**
   - a short text;
   - optionally a small table or chart spec, which code draws from tool results;
   - sources, built by code (6.2).
8. **Output check** (9.2, chat rules). On failure, one rewrite; if it fails again → `OUTPUT_CHECK_FAILED`.
9. **Display and log.**
   - The answer is labelled "AI-generated".
   - Turns go to `chat_turns`; every tool call, SQL and token count goes to `agent_calls`.

**Conversational answers.** These are model text after the output check, not fixed messages:
- **Why did a score drop?** Explain that survey data can't tell why. The team is the best source; offer to add questions to the kit. Reference wording: "Survey scores don't tell us why they changed. Your team is the best source for that."
- **Change the screen** ("add Q02 to the overview"): explain how to use the Survey overview dropdowns.
- **Gallup materials don't cover it**: say so. Reference wording: "The Gallup materials I have don't cover that."
- **Individuals, other teams or predictions**: explain why the app does not provide that, and offer an alternative.
- **A feature that is not built yet** (`adjust_kit`, Action Assistant): say it is not available yet. Code adds a "Go to {page}" button.
- **Navigation**: code adds a "Go to {page}" button. The page changes only when the manager clicks it.

### 6.2 Chat sources

- **Numbers**: "Data source: {page} {year}" (for example "Score record 2026"), with a button that opens that page. Never show SQL.
- **Gallup material**: document name and page, collapsed by default. Expanding shows one or two sentences only (copyright).
- **History**: the decision date and its cycle. Earlier actions have no cycle number, so show the date only.

### 6.3 Shell

- Sidebar:
  - Home, Survey overview;
  - "This cycle", with "Open all" and the 4 phases / 7 steps (collapsible; the current step tagged "Now"; steps 3 and 4 dashed, grey, tagged "Soon", not links, never done);
  - Records: Score record, Decision History;
  - the Demo date picker;
  - "Synthetic demo data".
- Header:
  - team switcher (in demo mode, all 38 teams);
  - a context line (for example "Cycle 1, 2026 survey · Goal: customer experience score · Today 2026-10-14");
  - the "Ask" button.
- The selected team is the **session team**; every tool and query uses it. Switching teams loads that team's Favorite view (or Default), chat history and active cycle, and never carries over another team's settings.

### 6.5 Survey overview and Score record

**Survey overview** (`/overview`):
- A headline sentence built from a template, for example "Engagement rose since 2025. 2 items fell 0.15 or more: Q02, Q07."
- A **Compare** select: 2026 with 2025, 2025 with 2024.
- A view bar: Default | ★ Favorite.
- Four tiles:
  - overall engagement, with a sparkline;
  - percentile, with band and "Synthetic Benchmark";
  - responses ("n of team size");
  - the count of items with a Decline flag.
- **"Your charts"**:
  - Default content: a table of this cycle's three items × survey years.
  - Cell colour shows the **score level**, not the change. The colour scale is TBD by the team; the back end returns a band per cell.
  - Hovering a cell shows that item's details.
- The **"Items & chart"** menu:
  - change the items;
  - switch to a line chart (at most 5 items);
  - add up to 3 charts: change by item (with the −0.15 line), the four need levels (`LEVELS_NOTE`), overall engagement over the years;
  - "Save as favorite" and "Reset".
- Business results: up to 8 metrics, only those the team has. Each shows better / same / worse in words; the goal is tagged; `EVIDENCE_NOTE` is shown.
- Collapsed "More charts" (response distribution when allowed).
- Every change is code only; no model call.

**Score record** (`/scores`):
- Read-only.
- Three cards: Needs attention, Overall engagement, Biggest change up.
- Views: Summary | Every year | Percentiles.
- Collapsible need levels, each with level mean, change and tags.
- The Q00 row.
- Business results 2024 to 2026 (the team's metrics only).
- "Download CSV".
- Collapsed "How these numbers are made".

MIN_N applies per survey on both pages.

### 6.6 Other pages

**Dashboard** (`/`):
- "Your next step": one sentence and one button.
- "This cycle at a glance": Goal and starting value → **This cycle's items** → focus items (shown only after the meeting record is confirmed) → commitments → review date.
- One item (the first focus item, or the first opportunity before the meeting) over the years. The next survey is shown as "?" with `NEXT_VALUE`.
- Footer: "One team only · no splits by people".

**Step 1** (`/results`):
- Goal card: a selector with all 8 metrics, unavailable ones grey with `KPI_NOT_AVAILABLE`; "The goal doesn't change the picks."; Change goal.
- "Still open from Cycle n", only when an earlier app cycle exists.
- Three cards, each with:
  - verbatim item text, mean, change, percentile and band;
  - "why this item", as AI draft or `CARD_FALLBACK`;
  - the Decline badge.
- "Why these three?" ruler from 1 (best) to 12 (lowest) with the three picks marked, and per pick its score rank, percentile rank and combined rank (user request 2026-11-02, OPEN_ITEMS #65), with "Rank 1 = best of 12. Combined = average of the two ranks. The goal and the drops never change the picks." and the AI explanation (AI draft).
- An overall line that expands in place into the 12 items by level.
- Bar button: "Plan the meeting".

**Step 2** (`/kit`) has three parts.
1. Choose topics.
   - The strength is ticked by default and discussed first; the manager can untick it so the time goes to the opportunities (user decision 2026-11-02, OPEN_ITEMS #67).
   - The two opportunities are checkboxes, each showing its change. Tick 1 or 2 (recommended 1; default the first opportunity).
   - Meeting length: 20 / 30 / 45 / 60.
   - Carried-over commitments brought from step 1.
   - Button "Create the kit".
2. Check the kit. The kit lists this cycle's three items for reference; questions and guidance cover only the ticked topics. It contains:
   - the agenda (minutes; the strength first);
   - Questions to ask (each marked "Gallup" with its source, or "Written by the app");
   - "For you, before" (only if a ticked item is manager-driven);
   - "Last time on {item}" (code, from Decision History and carry-overs), each row with an "Ask the team" follow-up question (Coach draft, or `FOLLOW_UP_TEMPLATE`);
   - Gallup guidance (quotes with sources);
   - a "Questions from the team" slot (empty until Demo 1).

   Every line is editable, with "Save kit edits". Chat can't change the kit in Demo 0.
3. Get ready: meeting date, "Print kit", "After the meeting: record it" → step 5.

Nothing is sent to the team. The team confirms the focus items in the meeting. If it picks an item that was not ticked, the manager can return to step 2 and add it.

**Step 5** (`/meeting`) has two tabs, "Meeting notes" and "Commitments".
- Notes tab:
  - Type or paste the notes, or upload a file.
    - `.txt` and `.pdf` are read by the back end with `pypdf`.
    - `.docx` only after the team approves `python-docx`; until then `UPLOAD_DOCX_PENDING`.
    - Other types, or files over 2 MB → `UPLOAD_UNSUPPORTED`.
  - Meeting date.
  - "Organize notes", with `NOTES_AI_NOTE`.
  - Key points, and "What the team said · word for word" (names replaced by "Team member").
  - `NAMES_TO_CHECK` when the model flagged possible names.
- Commitments tab:
  - "Focus items": choose 1 to 3 from this cycle's items.
  - A table: item (one of the focus items), action, owner (select from the team member list, or none), due date, and the quote it answers. AI suggestions are marked "AI suggestion", each with Accept / Remove.
  - "Edit team list".
  - Plan check (the fixed `PLAN_FLAG_*` / `PLAN_OK` text in Demo 0; warnings only).
  - First review date (default meeting date + 30 days).
  - "Save draft", "Confirm meeting record".

**Step 6** (`/track`):
- Progress ("1 of 3 done · 1 in progress") and the days to the review.
- Not started / In progress / Done per commitment.
- Reminder chips, with `REMINDERS_NOTE` and the next reminder dates:
  - to owners: 7 days before, 1 day before, overdue;
  - to the manager: Monday summary.
- `TRACK_NOTE`.
- "Open the review".

**Step 7** (`/review`):
- A route map at the top: Statuses → Team's answers → Evidence → Summary → Confirm (after the review: What next). Each part shows done, now or optional, and a click jumps to it. Steps 1, 3, 4 and 6 have the same map (`components/RouteMap.tsx`); steps 2 and 5 keep their own part tabs.
- This cycle's three items, with the focus items marked.
- 1 Confirm the statuses with the team: "Tracked" → "Team confirms", Not started / In progress / Done, and "Change one only if the team sees it differently".
- 2 The team's answers to "Did we do what we said?" and "Did it make a difference?" (free text, no rating).
- 3 Evidence side by side, always open (a ring of statuses, the two answers as colored chips, the goal's value before and a dashed "Next value" box):
  - what we did;
  - what the team noticed;
  - goal KPI and each focus item before/after, or "71.8 before · Next value: 2027 survey".
  
  `EVIDENCE_NOTE` sits beside every number.
- 4 Summary for the record (AI draft, optional), always open. Selected statuses use the ring's colors: Done green, In progress amber, Not started grey.
- "Save draft", "Confirm review".
- Then the sticky bar asks "Are the team's commitments done?" and holds the two answers: Keep going and Finish this cycle (`new_focus`). There is no second copy on the page. Change goal stays on step 1 (team decision 2026-11-02); Adjust the plan is not shown in Demo 0.

**Decision History** (`/history`):
- Item filter.
- Summary tiles: cycles in this app, items worked on before, follow-up reviews, commitments by status (counted by status only).
- Timeline: meeting ●, review ◆, review due ◇, Today.
- App cycles: goal, meeting, focus items, commitments (text, item, due date, status; **no owner**), reviews, decisions, record versions.
- **Earlier decisions** from the dataset (3.3): owner role as written, follow-ups, "Assessment at the time", "Why chosen", and `ORG_AVERAGE_NOTE`.
