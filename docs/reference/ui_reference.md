# UI reference (from the team's desktop design canvas)

## Simplicity rules (these win over anything below)

The manager should always know the one thing to do on each screen.

1. **One task per screen.** Each workflow screen opens with "Step N of 4", a task title ("Read your results", "Prepare the conversation", "Record what the team decided", "Check in with the team") and one sentence saying what to do.
2. **One primary action, always in the same place**: a sticky bottom bar with a short "what happens next" line on the left and the single primary button on the right ("Prepare the conversation", "I've had the meeting", "Confirm meeting record", "Confirm review"). At most one secondary button beside it ("Print kit", "Save draft").
3. **Only what the task needs is open.** Everything else sits in collapsed `<details>` sections (Streamlit: `st.expander`), closed by default: "Why these three?", "See all 12 items", "Before the meeting: 2 questions for you", "Gallup guidance", "Last time on Q02", "What the team said", "See the evidence side by side", "Summary for the record (AI draft)".
4. **No right-hand panel.** The assistant opens from one "Ask the assistant" button in the top bar (a drawer; Streamlit: sidebar chat or `st.popover`). The Action assistant's three buttons live inside that drawer on steps 3–4.
5. **One reading column**, max width 980 px, centred. No more than three cards side by side.
6. **Sidebar labels are verbs**: Dashboard · Read results · Prepare · Record decisions · Review · Score record · Decision history. Done steps show a green check, the current step is filled.
7. **Dashboard = "Your next step" + three numbers + one chart.** Need levels and full tables live in Score record.
8. **Next-step choices** (Keep going / Adjust the plan / New focus / Change goal) appear only after "Confirm review", not before.


Use this as the look for both the mockup and the real Streamlit app. Streamlit cannot match it pixel for pixel; keep the structure, colours and type, and use `st.markdown` with small inline CSS only where Streamlit's defaults get in the way.

## Layout (1440 px desktop)

| region | width | content |
| --- | --- | --- |
| Left sidebar (white) | about 220 px | Product name; "Dashboard"; "This cycle" with the four screens as workflow steps: 1 Results (set goal, read results), 2 Conversation kit, 3 After the meeting, 4 Review. Each shows done (green check), current (filled), upcoming (outline). Then "Records": "Score record", "Decision history". Footer: "Synthetic demo data. No real people, teams or Gallup client data." |
| Top bar (white) | full | Team selector, short context ("2026 survey, 18 of 21 responded" or "Goal: turnover rate"), pill "Synthetic demo data" on the right |
| Main column | flexible | The screen's content, top to bottom in the order the manager works. One primary button at the end leads to the next screen. |
| Right panel (white) | about 300 px | Screens 1–2: chat ("Ask about these results" / "Adjust the kit"). Screens 3–4: Action assistant buttons plus chat |

## Colours (based on the colours in the instructor's Gallup PDFs)

| token | hex | use |
| --- | --- | --- |
| page | #F7F7F5 | page background (near white) |
| surface | #FFFFFF | panels, sidebar, top bar |
| ink | #242729 | text; dark "next step" banner (Gallup charcoal) |
| muted | #5F6366 | secondary text |
| line | #E2E3E0 | hairline borders and dividers |
| brand green | #009C4E | accents, strength marks, current-step indicator (Gallup green; not for small text on white) |
| action green | #007A3D, hover #005F2F | primary buttons and links (white text passes 4.5:1) |
| green tint | #E8F4EC | current nav item, selected states |
| High band | #00663A on #E2F3E8 | strength, 75th and above |
| Middle band | #6B4E00 on #FFF3D6 | 50th to 74th, partly done |
| Low / decline | #8A1C16 on #FBE3E0 (mark #B3261E) | below 50th, Decline Indicator |

Colour never carries meaning alone: every band shows its number and label ("55th Middle"). Do not use the Gallup logo, wordmark or name as our product's brand; the product is "State of the Team".

## Type

- Interface: Libre Franklin (Google Fonts). Page titles large and light (300, 36 px); section headings 600; body 15 px; tabular numbers.
- Q12 statements, meeting notes and team quotes: Newsreader (serif), like Gallup's serif statements.
- Step label above each title: small, tracked uppercase, green ("STEP 2 OF 4"), echoing the level labels in Gallup's hierarchy PDF. Everything else sentence case.
- Shapes: 6–8 px radius, hairline borders, no shadows; light white sidebar with a green bar on the current item.

## Screen specifics

0. **Dashboard (home, opens first)** — dark banner saying where the manager is in the cycle with one button to continue; "Overall engagement, Q01 to Q12" (current mean, change, percentile, line chart across all surveys with n under each year); "Need levels" table (score, change, lowest item; Basic needs highlighted when it drops); three small panels: response (n of invited, response rate), goal KPI by year (bars, "for reference only; not evidence of cause"), commitments (done vs still open from earlier cycles); a strip "Picked for this cycle" with the three items; footer note that the page covers one team only, with no cross-team comparison and no splits by people. Read-only; code computes everything; no model call.
5. **Score record** — one table of every survey for this team: rows Q01–Q12 grouped by level plus an Overall row and Q00; columns per survey year with n, change since the previous survey, a small trend line, current percentile; toggle Means / Percentiles; "Download CSV". Below it, business results by year with the current goal marked. Below-threshold years show "Results hidden". Read-only.
6. **Decision history** — a vertical timeline, newest cycle first. Each cycle: goal and starting value, items picked / chosen, team quotes, commitments with status, each review with the three kinds of evidence (frozen values), decisions with dates, record version info, buttons "Show versions" and "Edit confirmed record". Filter by item.

1. **Results** — goal bar; heading "What to talk about with your team" with overall mean, change and percentile in one line; the three picks as one band with three columns (coloured top edge: green strength, red and ochre opportunities); "All twelve items, by need level" grouped Basic needs → Individual contribution → Teamwork → Growth, then Q00; each row has a small dot line (hollow = previous survey, filled = now, scale 3.5–5); Synthetic Benchmark note under the table.
2. **Conversation kit** — focus-item chips and length selector; agenda with a proportional time bar; "For you, before the meeting" (manager self-reflection, only for manager-driven items) beside "Questions for the team"; Gallup guidance (quotes with source); "Last time on Q02" from decision history; buttons "Print kit", "Save kit edits", "I've had the meeting".
3. **After the meeting** — notes on the left (serif), organized result on the right: team quotes, commitments table with owner chips ("You" vs team member), plan check with a manager-vs-team ownership bar; bottom bar with first review date, "Save draft", "Confirm meeting record".
4. **Review** — status per commitment as a three-way segmented control (Done / Partly / Not done); the two questions side by side; three kinds of evidence in one panel ("What we did", "What the team noticed", goal KPI before / now with "For reference only; not evidence of cause."); summary; four next-step buttons.

## Interaction and accessibility rules (Vercel Web Interface Guidelines + ui-ux-pro-max checklist)

- Real `<button>` for actions, real `<a href>` for navigation; never clickable divs. Every control has a visible label; icon-only buttons get `aria-label`.
- Visible focus ring on every control (`:focus-visible`, 3 px action colour); hover state on every button and link; `cursor: pointer` on clickable things.
- "Skip to main content" link at the top of each page; headings in order (h1 → h2 → h3).
- Segmented status controls: a `role="group"` of buttons with `aria-pressed`; chips are checkboxes inside their label.
- No emoji or text glyphs as icons; use inline SVG (Lucide-style strokes).
- Text contrast at least 4.5:1; colour never carries meaning alone.
- Tabular numerals in every numeric column; minus sign U+2212; real ellipsis "…" at the end of placeholders and loading text; curly quotes for quotations.
- Errors shown inline under the field with the fix, focus moved to the first error, nothing saved. Status updates announced with `role="status"`.
- Async buttons stay enabled until the request starts, then show a spinner and "Generating…".
- Ask before history-changing actions (Change goal); never delete records.
- Respect `prefers-reduced-motion`; no decorative animation.
- Check at 1440, 1024, 768 and 375 px. Below 1024 the assistant panel moves under the main column; below 768 the sidebar becomes a top bar.
- Sentence case for headings and buttons (team choice; Vercel's guideline prefers Title Case, frontend-design prefers sentence case).

## States every screen must handle (see canvas "UX · Key states")

Results hidden (fewer than 5 respondents) · step not reached yet (`First, {requirement}.` + "Go to …") · generating (spinner, rest of the page usable) · AI unavailable (fallback text, `MODEL_UNAVAILABLE`) · empty screen (EMPTY_SCREEN_2/3/4 with one action) · change goal confirmation (SAME_DISCUSSION_QUESTION, Yes / No / Cancel) · blocked input (INPUT_BLOCKED inline) · saved / confirmed feedback.
