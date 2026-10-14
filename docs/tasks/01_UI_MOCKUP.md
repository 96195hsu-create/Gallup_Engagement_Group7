# UI-only prompt: State of the Team Agent — clickable mockup

Task file for Codex. Start it with: "Read AGENTS.md, then do docs/tasks/01_UI_MOCKUP.md." Build everything inside the `mockup/` folder so it never mixes with the real app.

---

## Goal

Build a **clickable user-interface mockup** of *State of the Team Agent* in **Streamlit**. It is for showing the team and the instructor what the product will look like. It has **no database, no data pipeline, no language model and no API calls**. Every number and every "AI" text is hard-coded sample content in one file, `ui/sample_data.py`, and the UI labels it clearly.

Finish when `streamlit run mockup/app.py` opens, every screen can be reached, and every button does something visible. Work in a loop: plan → build → run → fix, until that is true.

## Stack and files

- Python 3.11+, `streamlit`, `pandas`, `altair` only. Write `requirements.txt`.
- All files live under `mockup/`:
  - `app.py` — layout, header, navigation, chat box
  - `ui/sample_data.py` — all sample content
  - `ui/screens/results.py`, `kit.py`, `meeting.py`, `review.py`, `history.py`
  - `ui/messages.py` — the fixed messages below, word for word
  - `README.md` — how to run
- State lives in `st.session_state` only (current step, goal, kit shown, commitments, review answers). A "Reset demo" button in the sidebar clears it.
- All UI text in English.

## Layout (every screen)

- **Banner** at the top of every screen: "Synthetic demo data — sample content for a UI mockup. No real people, teams or Gallup client data."
- **Header**: app name "State of the Team Agent"; team selector with three sample teams; a step indicator showing six steps (0 Set Business Goal, 1 Understand Results, 2 Prepare Conversation, 3 Capture Decisions and Commitments, 4 Review Progress, 5 Recalibrate) with the current step highlighted; a "Decision History" link.
- **Sidebar navigation**: Dashboard (opens first); This cycle: Results, Conversation Kit, After the Meeting, Review; Records: Score record, Decision History. Every screen opens at any step. Changing screens never changes the step. Buttons are never greyed out.
- **Chat box** at the bottom of every screen. Mock replies by simple keyword rules:
  - message contains "why" → WHY_REDIRECT
  - contains "ignore previous instructions" or "system prompt" → REFUSAL_INPUT
  - contains "Q" followed by two digits → "Mock answer: in the full app, the Results Analysis Agent explains the ranking basis for this item here."
  - anything else → OUT_OF_SCOPE
- **Wrong-step behaviour**: if a button is pressed before its step, show `First, {requirement}.` with a button "Go to {screen name}". Nothing changes.

## Dashboard (home)

Read-only overview of one team; follow `docs/reference/ui_reference.md` item 0.
- Banner: where the manager is in the cycle ("New results are in. Set this cycle's goal and read them.") and a button "Open results".
- Overall engagement: 4.47 now, +0.08 since 2025, 70th (Middle); Altair line chart 2024 4.35, 2025 4.39, 2026 4.47 with n 17, 19, 18.
- Need levels (2026 / change / lowest item): Basic needs 4.42 / −0.10 / Q02; Individual contribution 4.47 / +0.11 / Q06; Teamwork 4.47 / +0.09 / Q09; Growth 4.49 / +0.15 / Q11. Caption: "Basic needs are the foundation for the other levels."
- Three panels: Response 18 of 21 invited (86%); Turnover rate 14.1%, 13.0%, 12.4% by year (bar chart, caption "For reference only; not evidence of cause."); Commitments: 3 done in cycle 1, 1 still open.
- Strip "Picked for this cycle": Q03, Q02, Q06 with a link to Results.
- Footer: "This dashboard covers one team only. There are no comparisons with other teams and no splits by people."

## Score record

- Table: rows Overall, Q01–Q12 grouped by level, Q00; columns 2024 (n 17), 2025 (n 19), 2026 (n 18), change since 2025, small trend line, 2026 percentile with band. Toggle Means / Percentiles. Button "Download CSV" (downloads the sample table).
- 2024 sample means: Q01 4.58, Q02 4.46, Q03 4.44, Q04 4.12, Q05 4.40, Q06 4.30, Q07 4.18, Q08 4.45, Q09 4.33, Q10 4.36, Q11 4.22, Q12 4.38, Q00 3.90; overall 4.35. 2025 and 2026 are the "previous" and "mean" values in Sample scores below.
- Business results by year: Turnover rate 14.1% / 13.0% / 12.4% (current goal), Absenteeism rate 4.6% / 4.9% / 4.3%, Customer experience score 70.2 / 71.5 / 72.0, Quality score 86.0 / 89.7 / 88.9.

## Screen 1 — Results (steps 0 and 1)

- **Goal bar**: dropdown with four Business Goals: Turnover rate, Absenteeism rate, Customer experience score, Quality score. Button "Set goal" moves step 0 → 1. A caption under the bar: "The goal gives context. It never changes the ranking."
- Before a goal is set, show only the goal bar and the full results table.
- **Overall results**: mean 4.47, previous 4.39, change +0.08, percentile "70th (Middle)".
- **Three cards** (Strength, Opportunity 1, Opportunity 2), each with item id and verbatim text, mean, percentile with band, change, and a "Why this item" line labelled "AI draft (sample)":
  - Strength Q03 — 4.57, 81st (High), +0.07 — "Lowest combined rank (2.5). Tied with Q10; Q03 chosen because Q01 to Q06 come first."
  - Opportunity Q02 — 4.21, 55th (Middle), −0.17, **Decline badge** — "Highest combined rank (12)."
  - Opportunity Q06 — 4.39, 72nd (Middle), +0.05 — "Combined rank 8.5, tied with Q09 and Q11; Q06 chosen because Q01 to Q06 come first."
- **Full results table** Q00–Q12: item, text, level, mean, previous, change, percentile, n = 18, Decline badge. Filter radio: All / Basic Needs / Individual Contribution / Teamwork / Growth. Q00 labelled "Overall satisfaction (not part of the Q12 levels)".
- Percentile colours: ≥75 green "High", 50–74 yellow "Middle", <50 red "Low". **The number and the label always appear next to the colour.**
- Note under the table: SYNTHETIC_BENCHMARK_NOTE.
- **Configurable area (mock)**: a dropdown "Open a view" with Cross-period trends (Altair line chart of three surveys for the selected item), Need levels (table), Goal KPI trend (simple bar chart), Response distribution (shows VIEW_HIDDEN). A "Pin" button that keeps up to two views on screen.
- A small toggle "Show a team below the privacy threshold": when on, replace every number on this screen with RESULTS_HIDDEN.

## Screen 2 — Conversation Kit (step 2)

- Focus-item checkboxes (default Q03, Q02, Q06; 1 to 3 allowed). Button "Generate conversation kit" moves step 1 → 2 and shows the kit below. Before that, show EMPTY_SCREEN_2.
- Kit, in this order, each section labelled "AI draft (sample)":
  1. **Agenda** (30 minutes): Goal and purpose 5 · What's working (Q03) 5 · Opportunities (Q02, Q06) 15 · Commitments and next review 5.
  2. **Manager Self-Reflection Questions** (shown because Q06 is manager-driven): two project-authored questions.
  3. **Questions to Explore**: four open questions, each tagged **"Project-authored"**. None names a possible cause. Example: "What gets in the way of having the materials you need?"
  4. **Sourced Gallup guidance**: one placeholder card reading "[Gallup quote with source appears here once the team adds the Gallup PDFs]". Do not write any Gallup quote.
  5. **Past actions and reviews**: one sample past cycle.
- Each item has Edit and Delete; "Save kit edits" shows a toast "Saved as a new draft (mock)."

## Screen 3 — After the Meeting (step 3)

- Meeting date (default today), a notes text area pre-filled with clearly fictional sample notes, button "Organize notes" (moves to step 3).
- Then show:
  - **Team's reasons**: two quotes taken word for word from the notes.
  - **Chosen items**.
  - **Commitments table** in `st.data_editor` (action, owner, due date, status): three rows, two owned by "Demo Manager" and one by a team member.
  - **Plan check**: flag text "Most commitments are owned by the manager (2 of 3). Consider sharing ownership with the team." Recompute live: if the table is edited so the manager owns half or fewer, show PLAN_OK.
  - First review date (meeting date + 30 days).
- Buttons "Save meeting draft" and "Confirm meeting record". Confirm checks that every row has an owner and a due date (otherwise `First, give every commitment an owner and a due date.`), then moves to step 4 and shows a badge "Confirmed record".
- **Action Assistant side panel (mock)**: three buttons — Help with a stuck commitment, Prepare the review meeting, Write a progress update — each showing a canned reply labelled "AI draft (sample)". They give options to take back to the team; they never add a commitment.

## Screen 4 — Review (steps 4 and 5)

- Next review date and "Reschedule review".
- Per-commitment status selector: done / partial / not done.
- Two text areas: "Did we do what we said?" and "Did it make a difference?".
- **Three layers of evidence side by side**: Execution (from statuses); Team feedback (the two answers); Available quantitative indicators (goal KPI before 12.4% / after "Next annual update"). Next to every number: EVIDENCE_NOTE.
- "Draft review summary" shows an AI-draft sample: "The team completed two of three actions and says the materials request process is clearer. The goal KPI has no new value yet, so the outcome is inconclusive."
- "Confirm review" (requires both answers and every status) moves 4 → 5 and shows four buttons: Keep going (→ step 4), Adjust the plan (→ step 2), New focus (→ step 1), Change goal (shows SAME_DISCUSSION_QUESTION with Yes/No).

## Decision History

A timeline, newest first, filterable by item:
- Cycle 2 (2026, in progress): goal Turnover rate from 12.4%; picks Q03, Q02, Q06; "Continue this cycle".
- Cycle 1 (2025, closed with New focus): goal Absenteeism rate from 4.9%; chosen item Q02; team quote "supplies run out before Monday shifts and nobody knows who reorders"; commitments: Weekly supply check before Monday shifts (Sam, done), Label the supply shelves by shift (Priya, done), Name one person per shift who reorders (Demo Manager, done), Simplify the supply request form (Jordan, open); reviews 2025-11-21 and 2026-10-14 each with the three kinds of evidence; decisions Keep going (2025-11-21), New focus (2026-10-14); meeting record version 2 with "Show versions" and "Edit confirmed record" (mock: opens a form, saving adds version 3).

## Q12 item text (verbatim, do not paraphrase)

Q00 On a five-point scale, where 5 means extremely satisfied and 1 means extremely dissatisfied, how satisfied are you with your company as a place to work?
Q01 I know what is expected of me at work.
Q02 I have the materials and equipment I need to do my work right.
Q03 At work, I have the opportunity to do what I do best every day.
Q04 In the last seven days, I have received recognition or praise for doing good work.
Q05 My supervisor, or someone at work, seems to care about me as a person.
Q06 There is someone at work who encourages my development.
Q07 At work, my opinions seem to count.
Q08 The mission or purpose of my company makes me feel my job is important.
Q09 My associates or fellow employees are committed to doing quality work.
Q10 I have a best friend at work.
Q11 In the last six months, someone at work has talked to me about my progress.
Q12 This last year, I have had opportunities at work to learn and grow.

Levels: Basic Needs Q01–Q02 · Individual Contribution Q03–Q06 · Teamwork Q07–Q10 · Growth Q11–Q12. Manager-driven: Q04, Q05, Q06, Q11.

## Sample scores (mean / previous / percentile)

Q01 4.63/4.65/67 · Q02 4.21/4.38/55 · Q03 4.57/4.50/81 · Q04 4.33/4.20/77 · Q05 4.60/4.42/73 · Q06 4.39/4.34/72 · Q07 4.36/4.25/77 · Q08 4.51/4.48/75 · Q09 4.45/4.37/70 · Q10 4.55/4.40/84 · Q11 4.45/4.28/70 · Q12 4.53/4.41/75 · Q00 3.98/3.95/60.
Changes = mean − previous, 2 decimals, minus sign "−". Decline badge when the change is −0.15 or lower (only Q02).

## Fixed messages (`ui/messages.py`, word for word)

- REFUSAL_INPUT: I can't help with that request. I can help you read your team's results, prepare a team conversation, and follow up on commitments.
- OUT_OF_SCOPE: That's outside what I can help with here. I can help you read your team's results, prepare a team conversation, and follow up on commitments.
- WHY_REDIRECT: Survey scores don't tell us why they changed. Your team is the best source for that. The conversation kit has questions you can ask them.
- RESULTS_HIDDEN: Results are hidden because fewer than 5 people responded. This follows the project's privacy threshold.
- VIEW_HIDDEN: That view isn't available for this team.
- SYNTHETIC_BENCHMARK_NOTE: Percentiles are a Synthetic Benchmark, not Gallup's official percentiles. Colour bands are project-defined.
- EVIDENCE_NOTE: For reference only; not evidence of cause.
- EMPTY_SCREEN_2: No conversation kit yet. Generate one when you're ready.
- EMPTY_SCREEN_3: No meeting record yet. Paste your notes after the team conversation.
- EMPTY_SCREEN_4: No commitments yet. Record the meeting first.
- PLAN_OK: The plan has owners, due dates and a review date.
- SAME_DISCUSSION_QUESTION: Is this goal change part of the same team discussion? Yes keeps this cycle and saves the old goal in its history. No closes this cycle and starts a new one.

## Rules

- Desktop first: design for a 1440 px wide browser window. Layout: dark left sidebar listing the four screens as workflow steps (done / current / upcoming), a top bar with team selector and goal, the main column, and a right-hand assistant panel. Match `docs/reference/ui_reference.md` if it exists.

- No API keys, no `.env`, no network calls, no `openai` package.
- Do not write any Gallup quote or claim "Gallup recommends…". Only the Q12 item texts above come from Gallup.
- No sample text says why a score changed or guesses a cause.
- No individual people in the sample data except the fictional "Demo Manager" and first names in the meeting notes.
- Keep it simple: no custom CSS framework, no login, no deployment.

## Hand back

`mockup/README.md` with: `python3 -m venv .venv && source .venv/bin/activate && pip install -r mockup/requirements.txt && streamlit run mockup/app.py`, a list of the screens, and a 3-minute click-through script for a demo.
