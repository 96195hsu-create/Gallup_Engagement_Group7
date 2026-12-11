# UI reference (updated 2026-10-22)

The running web app (`localhost:3000`, Next.js) is the design reference. The images in `docs/design/screens/` were exported from it on 2026-10-19 (team "Support Center - Evening", demo date 2026-10-14). Numbers, thresholds and wording in this file yield to `docs/SPEC.md` v1.7.

This file replaces the older canvas-design reference (Streamlit era, deleted 2026-10-22). Do not port the app to Streamlit and do not "restore" an older canvas design.

> **Status, December 2026:** kept as the October reference. The changes in section 1 are done, steps 3 and 4 and the other
> "Soon" or "Demo 1" parts are built, and later owner decisions (`spec/OPEN_ITEMS.md`) changed some screens. The screens as
> they are now: `docs/USER_GUIDE.md`.

## 1. Changes still to make to the running app

These are listed in task 03 Part A.

| where | the app shows now | change to |
| --- | --- | --- |
| everywhere | "Results show from 5", "fewer than 5 responses are hidden" | MIN_N 4 on team size; `RESULTS_HIDDEN` |
| header | "Ask the assistant" | "Ask" button at the top right of every page |
| chat answers | "AI draft" | "AI-generated" ("AI draft" stays on content waiting for confirmation) |
| Dashboard | "Focus items" (the three picks) | "This cycle's items"; focus items only after the meeting record is confirmed |
| Survey overview | "Favourite", "☆ Save view" | "Favorite", "Save as favorite" in the "Items & chart" menu |
| Step 1 goal | four metrics | eight metrics; unavailable ones grey with "This team has no data for this metric." |
| Step 2 | 20 / 30 / 45 | 20 / 30 / 45 / 60; strength ticked by default (can be unticked), tick 1–2 opportunities |
| Step 5 | "Only what is in your notes is used." | `NOTES_AI_NOTE`; "AI suggestion" tags; owner from the team member list; focus items picker |
| Step 7 / Dashboard | "Next annual update" | "Next value: 2027 survey" |
| Decision History | "Team's view" | "Assessment at the time"; no owners on app commitments |
| percentiles for the demo team | 82nd / 24th / 38th | 83rd / 23rd / 37th after MIN_N = 4 |

## 2. Whole app

- **Routes:**
  - `/` Home, `/overview` Survey overview, `/scores` Score record, `/history` Decision History;
  - step routes: `/results` (step 1), `/kit` (step 2), `/meeting` (step 5), `/track` (step 6), `/review` (step 7);
  - steps 3 Invite and 4 Gather input are in the sidebar as "Soon" and are not built.
- **Sidebar:**
  - Home, Survey overview;
  - "This cycle", with "Open all" and the 4 phases / 7 steps (collapsible; the current step tagged "Now"; steps 3 and 4 dashed, grey, "Soon", not links);
  - Records: Score record, Decision History;
  - under the steps, **Close or delete this cycle** (once a goal is set);
  - at the bottom, a **Demo date** picker and "Synthetic demo data".
- **Header:**
  - team switcher (all 38 teams in demo mode);
  - a context line (for example "Cycle 1, 2026 survey · Goal: customer experience score · Today 2026-10-14");
  - the **Ask** button, which opens the chat side panel. The Action Assistant (Demo 1) lives in that same panel.
- **Sample data:** 2026 survey, 55 of 68 responded. Picks: Q12 (strength), Q07 and Q02 (opportunities, both with a decline flag). Goal: Customer experience score, starting value 71.8.
- **Primary actions:** each page has one primary button. When a prerequisite is missing, the page shows `MISSING_PREREQ` with a "Go to" button and never greys the button out.

## 3. Pages

**Home (`/`):**
- a dark "Your next step" hero with one green button;
- "This cycle at a glance": Goal → This cycle's items → focus items (after confirmation) → Commitments → Review;
- a line chart of one item over 2024–2026, with 2027 shown as "?" and "Next value: 2027 survey";
- footer "One team only · no splits by people".

**Survey overview (`/overview`):**
- a headline sentence;
- a **Compare** select;
- Default | ★ Favorite;
- four KPI tiles: overall engagement with sparkline, percentile with band and "Synthetic Benchmark", responses, items with a decline flag;
- **"Your charts"**: a table of this cycle's three items × years, with cells coloured by score level (not change), and hover for details;
- the **"Items & chart"** menu: change items, line chart (≤ 5 items), add up to 3 charts (change by item with the −0.15 line, need levels, overall engagement), "Save as favorite", Reset;
- "Business results" tiles for the metrics the team has (better / same / worse; the goal tagged; "For reference only; not evidence of cause.");
- collapsed "More charts".

**Step 1 (`/results`):**
- a goal card (eight metrics, unavailable ones grey; "Change goal"; "The goal doesn't change the picks.");
- three item cards;
- "Why these three?": a 1–12 ruler (green best end, red lowest end) with the three picks marked, and one line per pick (score rank, percentile rank, combined), with an AI explanation marked "AI draft". The strength card is green, opportunity cards are red;
- an "Overall … Show all 12 items" card that expands in place.
- Bar button: "Plan the meeting".

**Step 2 (`/kit`):** a 3-part stepper.
1. Choose topics: the strength is ticked by default and can be unticked; tick 1–2 opportunities; choose the length.
2. Check the kit: side tabs for Agenda, Questions to ask, For you before, Last time on Qxx, Gallup guidance. Every line has Edit; "Save kit edits".
3. Get ready: meeting date, "Print kit", "After the meeting: record it".

**Step 5 (`/meeting`):** one page with side tabs "Meeting notes" and "Commitments".
- Notes tab:
  - type or paste the notes, or upload `.txt` / `.pdf`;
  - meeting date;
  - "Organize notes" with `NOTES_AI_NOTE`;
  - key points and word-for-word quotes, with names shown as "Team member";
  - `NAMES_TO_CHECK` when needed.
- Commitments tab:
  - a focus items picker;
  - a table: item, action, owner (select), due date, the quote it answers. "AI suggestion" tags carry Accept / Remove;
  - "Edit team list";
  - the plan check line (warnings only);
  - the first review date;
  - "Save draft", "Confirm meeting record".

**Step 6 (`/track`):**
- a tag "Reminders show in the app only";
- status per commitment (Not started / In progress / Done);
- reminder chips: to owners 7 days before, 1 day before, Overdue; to you a Monday summary ("Fixed wording · preview only, nothing is sent");
- `TRACK_NOTE`.
- Bar: "Open the review".

**Step 7 (`/review`):**
- this cycle's items, with the focus items marked;
- 1 "Confirm the statuses with the team";
- 2 the two text boxes ("Did we do what we said?" / "Did it make a difference?");
- "See the evidence side by side" ("71.8 before · Next value: 2027 survey");
- "Summary for the record (AI draft)";
- Save draft / Confirm review, then the sticky bar asks "Are the team's commitments done?" with Keep going / Finish this cycle. Change goal stays on step 1.

**Score record (`/scores`):**
- "Download CSV";
- three cards: Needs attention, Overall engagement, Biggest change up;
- views: Summary | Every year | Percentiles;
- "Jump to a level" and collapsible levels;
- the Q00 row;
- business results 2024–2026, for the team's metrics;
- "How these numbers are made".

**Decision History (`/history`):**
- item filter and "Jump to" pills;
- summary tiles;
- action tracking by status ("counted by status, not whether they worked");
- a clickable timeline (● meeting, ◆ review, ◇ review due, Today);
- the current cycle card, with no owners;
- **Earlier decisions** cards, each with:
  - What they tried (owner role, due date);
  - Follow-ups (date · outcome label · note);
  - **Assessment at the time**;
  - **Why chosen** (This team / Org. average / Gap) with `ORG_AVERAGE_NOTE`.

## 4. Colours

| token | hex | use |
| --- | --- | --- |
| page | #F2F3F1 | page background |
| surface | #FFFFFF | cards, sidebar, top bar |
| ink | #242729 | text; dark "next step" banner |
| muted | #5F6366 | secondary text |
| line | #E2E3E0 | borders |
| brand green | #009C4E | accents, current step (not for small text on white) |
| action green | #007A3D, hover #005F2F | primary buttons and links |
| High band | #00663A on #E2F3E8 | 75th and above |
| Middle band | #6B4E00 on #FFF3D6 | 50th to 74th |
| Low / decline | #8A1C16 on #FBE3E0 (mark #B3261E) | below 50th; Decline Indicator |

Colour never carries meaning alone: every band shows its number and label ("83rd (High)"), and every change shows an arrow and the number. Do not use the Gallup logo or wordmark as the product's brand; the product is "State of the Team".

## 5. Interaction and accessibility

- Use a real `<button>` for actions and a real `<a href>` for navigation. Every control has a visible label; icon-only buttons get `aria-label`.
- Show a visible focus ring on every control. Every button and link has a hover state.
- Headings are in order. There is a "Skip to main content" link.
- Text contrast is at least 4.5:1. The minimum text size is 12 px.
- Use tabular numerals in numeric columns and the minus sign U+2212.
- Show errors inline with the fix; nothing is saved on error. Announce status updates with `role="status"`.
- Async buttons show a spinner and "Generating…"; the rest of the page stays usable.
- Ask before history-changing actions (Change goal). Never delete records.
- Respect `prefers-reduced-motion`.
- Check at 1440, 1024, 768 and 375 px. Below 1024 the chat panel overlays the page; below 768 the sidebar becomes a top bar.

## 6. States every screen must handle

- results hidden (`RESULTS_HIDDEN`);
- step not reached yet (`MISSING_PREREQ` + "Go to …");
- generating;
- AI unavailable (fallback text; `MODEL_UNAVAILABLE` in chat);
- empty screen (`EMPTY_STEP_*`);
- change goal confirmation (`SAME_DISCUSSION_QUESTION`);
- blocked input (`INPUT_BLOCKED` inline);
- chat usage limit (`USAGE_LIMIT_HOURLY` / `USAGE_LIMIT_DAILY`);
- saved / confirmed feedback.
