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

## Type and layout details (focus version)

- Interface font Source Sans 3; Q12 statements, questions, notes and quotes in Newsreader serif.
- Page background light grey #F2F3F1; every content block is a white card (radius 10 px, border #E2E3E0). Sidebar and top bar white.
- Each workflow page starts with a green "Step N of 4" pill, a bold 36 px title and one sentence.
- **Numbered tasks inside the page**: each card heading has a dark numbered circle (1, 2). A finished task shows a green check and "Done". The task to do now has a 2 px green border, a soft green halo and a "Do this now" pill.
- **Fixed charcoal action bar** at the bottom (#242729): "Next step" + one sentence on the left; one large green button (#009C4E, 19 px bold white text, arrow or check icon) on the right; at most one outline secondary button.
- Results: the three items as three cards side by side; the opportunity that dropped gets a full red border; strength/opportunity shown as solid pills.
- Prepare: agenda with a proportional time bar; questions in grey rows with coloured item pills.
- Dashboard: charcoal "Your next step" banner with a green left edge and one green button; three white number cards; one trend chart card.
- Secondary content in white collapsed cards (st.expander).
- Only 200 ms colour transitions on hover; reduced motion respected.

## Screen specifics

0. **Dashboard (home, opens first)** — dark banner saying where the manager is in the cycle with one button to continue; "Overall engagement, Q01 to Q12" (current mean, change, percentile, line chart across all surveys with n under each year); "Need levels" table (score, change, lowest item; Basic needs highlighted when it drops); three small panels: response (n of invited, response rate), goal KPI by year (bars, "for reference only; not evidence of cause"), commitments (done vs still open from earlier cycles); a strip "Picked for this cycle" with the three items; footer note that the page covers one team only, with no cross-team comparison and no splits by people. Read-only; code computes everything; no model call.
0b. **Survey overview (basic analytics dashboard, read-only)**. It sits next to Dashboard in the nav.
   - Top-left headline sentence. Code builds it from a template, for example "Engagement rose for the third survey in a row. One item fell: Q02, …".
   - A row of 4 KPI tiles, big number first, then the change:
     - Overall mean and change;
     - Percentile (Synthetic Benchmark);
     - Responses (n of invited, rate);
     - Items with a decline flag. This tile gets the red border only when the count is above 0.
   - "Overall engagement over time": a line chart with n under each year. The note says that the axis is zoomed.
   - "The four need levels": a dot plot (hollow = previous survey, filled = now) with mean and change.
   - "Change since <previous>, every item": a diverging bar chart sorted by change, with a dashed line at −0.15.
     - Only flagged items are red.
     - Rises are muted green; small falls are grey.
   - "Business results": 4 small tiles, each with value, sparkline and change marked better/worse in words. The goal tile is tagged. Note: "for reference only; not evidence of cause".
   - "Compare" selector for the survey pair. No model call.
5. **Score record (visibility version)**
   - First, three "What to notice" cards:
     - Needs attention: the flagged item, red border, linked to this cycle;
     - Overall engagement;
     - Biggest rise.
   - Then one table. Columns: Item (code plus serif statement) | 2026 (bold, 18 px) | Change (mini diverging bar plus number) | 2024–2026 sparkline | Percentile (plain text, no badges).
   - Level group headers show the level mean and change.
   - The flagged row gets a light red background, a 4 px red left edge, and the tags "Decline" and "This cycle's item". All other rows stay neutral grey.
   - The view toggle is "Summary / Every year / Percentiles". "Download CSV" is a secondary button.
   - Business results table: the 2026 value is bold, earlier years are grey, and the change is marked better/worse in words.
   - The method notes go in a collapsed "How these numbers are made".
6. **Decision history (visibility version)**
   - 4 summary tiles: cycles; Q12 item worked on (pill); commitments ring (done of total); reviews held and next due.
   - A horizontal "Timeline" SVG across months:
     - each cycle is a band labelled with its Q item and goal;
     - ● marks a meeting, ◆ a review with its decision, ◇ a review that is due;
     - a "Today" line.
   - One card per cycle, newest first. The current cycle has a 2 px green border.
     - Header: cycle name, status chip, Q item pill with the serif statement, and a big ring with "x of y done".
     - Key facts row: goal, meeting date, record version.
     - Commitments, Reviews (three kinds of evidence) and Record versions are collapsible sections. The current cycle opens its commitments.
     - Closed cycles show the opening team quote and the decision chips.
   - Filter by Q12 item.

1. **Results** — goal bar; heading "What to talk about with your team" with overall mean, change and percentile in one line; the three picks as one band with three columns (coloured top edge: green strength, red and ochre opportunities); "All twelve items, by need level" grouped Basic needs → Individual contribution → Teamwork → Growth, then Q00; each row has a small dot line (hollow = previous survey, filled = now, scale 3.5–5); Synthetic Benchmark note under the table.
2. **Conversation kit** — focus-item chips and length selector; agenda with a proportional time bar; "For you, before the meeting" (manager self-reflection, only for manager-driven items) beside "Questions for the team"; Gallup guidance (quotes with source); "Last time on Q02" from decision history; buttons "Print kit", "Save kit edits", "I've had the meeting".
3. **After the meeting** — notes (serif), then commitment cards (see Visibility rules H) with owner chips ("You" vs team member), plan check with a manager-vs-team ownership bar; bottom bar with first review date, "Save draft", "Confirm meeting record".
4. **Review** — team confirms each status (pre-filled from Track; see M); the two questions side by side; three kinds of evidence in one panel ("What we did", "What the team noticed", goal KPI before / now with "For reference only; not evidence of cause."); summary; four next-step buttons.

## Visibility rules (instructor feedback after the demo, 2026-10-14)

**C. Records and analytics pages (dashboard best practice; RIB Software and Justinmind articles)**
- Lead with the one thing to notice, at the top left: a headline sentence or a "Needs attention" card.
- Show at most 4–6 cards in the first view.
- Big number first, then the change against the previous survey, then one line of context.
- Colour only signals: red only for a decline flag; green for the brand, the current cycle and done items; grey for everything else. No colour badges on every row.
- Match the chart to the question: a line for change over time, a diverging bar for change by item, a dot plot for level comparison, a table for exact numbers, a ring for completion counts.
- Put method notes and long details in collapsed sections.
- Label every axis. Say so when an axis does not start at the scale's minimum.

**A. Linked Q12 item, shown everywhere in the loop**
- From the moment the team chooses a focus item, every workflow page shows a "Linked Q12 item" strip under the page title. The strip has:
  - an item pill (Q code; red for a decline, ochre for an opportunity, green for a strength);
  - the verbatim statement in serif type;
  - one line of context: need level, current mean, change.
- Kit (before the choice): the strip lists the three picked items and says "The team picks one in the meeting."
- Meeting: the strip shows the chosen item with a "Change item" button. The commitments table has a "Q12 item" column.
- Review, Dashboard and Decision history: every commitment row carries the Q tag ("Q02 · owner · due date").
- Dashboard: a "This cycle at a glance" chain shows Goal (KPI, value) → Linked Q12 item → N commitments → review date. It also has a "<Q> over time" mini chart with a dashed "?" for the next survey.
- Decision history: each cycle card shows its linked item pill and the items it was chosen from. You can filter by item.

**B. Visual completion tracking (rings)**
- Action tracking uses a segmented SVG ring: green for Done, ochre for Partly, grey track for Not done or not started.
  - The centre text is a count, for example "2/3 done".
  - A legend beside the ring gives the count for each status.
- Each commitment row has a mini ring (about 20 px) and, on the Dashboard, a due-date countdown bar.
- Rings show **counts of commitments only**. They are never an effectiveness score, never a percentage of improvement, and never imply cause (SPEC: no effectiveness score, no causal claims).
- The source note next to the ring says: "Agreed with the team in this check-in, recorded by you. Shows what was done, not whether it worked."
- Code computes ring values from the commitment status records; the model never produces them.
- Accessibility rules for rings:
  - Rings carry `role="img"` and an `aria-label` such as "2 of 3 commitments done, 1 partly".
  - Colour is never the only signal: the legend and the centre text repeat the counts.
- Streamlit build: render rings as inline SVG via `st.markdown(..., unsafe_allow_html=True)` or as an Altair arc chart. No new dependency.

**D. Colour coding for every change (one rule for the whole app)**
- Every rise or fall, on every page, is shown as a change chip: an arrow, the absolute value, and a tinted background. This includes Results cards and table, Dashboard, Survey overview, Score record, Decision history and Review.
- Q12 and Q00 changes:
  - **green** ▲ rose (text #00663A, bg #E5F4EB, bar #2E9E5E);
  - **yellow** ▼ fell by less than 0.15, or no change (text #6B4E00, bg #FFF3D6, bar #C9A227);
  - **red** ▼ decline flag, fell 0.15 or more (text #8A1C16, bg #FBE3E0, bar #B3261E).
  - The same colours apply to level means, bars, sparklines and the dots in the item map.
- Business results: **green** when better, **yellow** when worse; the chip also says "better" or "worse". There is no red, because SPEC defines no threshold for business results.
- Colour is never the only signal: the arrow and the number are always shown. Every page with charts has a legend.
- Code computes the colour from the same Decimal change values; the model never chooses it.

**E. Score record: collapsible levels**
- One compact "Jump to a level" row sits inside the table card, not in a separate card. It has four pills: Basic needs Q01–02, Individual contribution Q03–06, Teamwork Q07–10, Growth Q11–12.
  - Each pill has a dot coloured by the worst change in that level.
  - Clicking a pill opens that level and scrolls to it.
- Each level is a collapsible section (`<details>` / `st.expander`). The summary shows:
  - the level name and item range;
  - counts by colour ("1 decline flag · 1 small fall", "4 rose");
  - the level mean and a change chip.
- A level that contains a decline flag opens by default and has a red left edge. The other levels start closed.
- "Open all" and "Close all" buttons. Q00 is listed separately. The colour legend is at the bottom of the card.

**G. Survey overview: default analysis, item selection, favourite view**
- **Default analysis: at most 5 panels** (shown when no favourite is saved). In order:
  1. Key numbers. Four tiles; the overall tile carries a small 2024–2026 sparkline.
  2. "Your selected items": cards for this cycle's three picked items.
  3. Change since the previous survey, every item. The diverging bar chart sits on the left.
  4. The four need levels: a dot plot on the right, with its legend under the heading.
  5. Business results: four tiles in one row.
  Everything else, such as "Overall engagement over time", sits in a collapsed "More charts" row at the bottom. The user can add any of them to a favourite view. Never show more than 5 panels in the default view.
- **One-row view bar** (about 70 px tall). From left to right:
  - a segmented control "Default | ★ Favourite";
  - the selected items as dark removable chips (code, colour-coded change dot, ×);
  - a dashed "+ Add or change" button that opens a popover;
  - on the right, "☆ Save view" (shows "Saved" when the current view is the favourite) and "Reset".
  - The popover holds the quick picks ("This cycle's three", "Decline flags", "All 12", "Clear") and toggle chips for Q01–Q12 and Q00, grouped by need level. It is closed by default and never takes page space.
  - Each selected item gets a card with the code pill, its level, the verbatim statement, the 2026 mean, a change chip, the percentile and a 2024–2026 line. The card is marked "Picked this cycle" when that applies.
- **After sign-in**: if a favourite exists, the page opens in it. A status banner says "Opened your favourite view. <items>, saved <date>." with a "Show default analysis" button. See the canvas board "Survey overview · favourite view after sign-in".
- Storage (**SPEC addition to confirm**):
  - one row per user in `user_preferences(user_id, overview_items, saved_at)`;
  - only the user's own "Save as my favourite" click writes it; the model never changes it (hard rule 5);
  - the favourite holds item codes only, never data;
  - Demo 0 has a single demo user, so the mockup keeps it in `st.session_state` and the app keeps it in SQLite.

**F. Decision history: jump to a cycle**
- A sticky "Jump to" bar under the title:
  - a pill per cycle; the current cycle is solid green and marked "Now";
  - an "Any cycle" select for long histories;
  - keyboard shortcuts `[` and `]` for the previous and next cycle (ignored while typing in a field).
- Each cycle card has an anchor (`#cycle-N`). Clicking a cycle band on the timeline jumps to its card.
- Streamlit build: use `st.query_params` or a `st.radio` / `st.segmented_control` at the top to choose the cycle, and render the chosen cycle first, expanded.

**H. Step 5 (Commit) is two pages: Meeting notes, then Commitments (2026-10-18)**
- Both pages share the heading "Record what the team decided". Under it sit two tabs: "1 Meeting notes" and "2 Commitments". Step 5 stays one step in the sidebar.
- **Meeting notes** (`Meeting.dc.html`):
  - **Add the meeting.** Two radio cards: "Type or paste notes" (the default) and "Upload a document" (Word, PDF or text file).
    - Typed notes: meeting date, a notes box (serif, saved as you type) and "Organize notes". Only what is in the notes is used.
    - Upload: a drop zone for docx, pdf or txt. Its text is extracted and handled exactly like pasted notes.
  - **Check what the AI pulled out.**
    - Key points: 3 to 5 bullets.
    - "What the team said": quotes copied word for word from the notes or document.
    - The full transcript is collapsed. Names in it are replaced with "Team member".
    - Everything here is an AI draft the manager can edit. The next-step bar says how many actions were found.
- **Commitments** (now side tab 2 of `Meeting.dc.html`, see section R): one compact table.
  - Columns: Q pill; action, with a small grey "answers “…”" line underneath; owner chip; due date picker.
  - The plan check is one line, and appears only when there is a flag.
  - "+ Add a commitment" and the first review date.
  - The bottom bar has "Save draft" and "Confirm meeting record".
- **Model and data.** Typed notes and documents use the existing `organize_notes` mode with the current deployments. Uploaded documents pass the input guard. **No audio or video and no speech-to-text** (team decision, 2026-10-18).

**I. Carry-over and owner reminders (team ideas, 2026-10-18)**
- **Carry-over.** When a cycle closes with commitments still Open or Partly, step 1 of the next cycle shows a card titled "Still open from Cycle N" above the tasks.
  - Each open commitment shows its Q pill, action, owner, original due date, status and the team quote it answered.
  - If that item fell again, a "Q02 fell again in 2026" tag is added.
  - Three choices: "Bring it to this meeting" (it appears in the kit under "Last time on Qxx" and as a draft commitment), "Close it with a reason" (a reason is required and recorded as a new record version) and "Decide later".
  - Nothing changes until the manager chooses. Decision history marks the commitment "Shown at the start of Cycle N".
  - **SPEC addition to confirm**: extend rule 7.4 (carry non-retired commitments) from "Adjust the plan" to "New focus", as an offer rather than automatic.
- **Owner reminders.** The Dashboard action tracker shows the next reminder date for each open commitment ("Reminder to Priya on 2026-10-20") and a "Remind now" button.
  - Default settings, on/off chips: "7 days before", "1 day before", "When overdue".
  - The text is a fixed template, not model-written, and the manager sees each reminder before it is sent.
  - Demo 0 shows reminders in-app only and sends nothing.
- **Considered and not adopted:**
  - A separate Meet → Commit → Fulfill loop for every Q12 item. It conflicts with one active cycle per team and with focusing on one item; the per-item view already exists through the Decision history item filter and the "Q02 in both cycles" tile.
  - A percentage progress bar. Rings with counts were kept so completion is never read as a score.

**J. Loop naming and two-level sidebar: 4 phases, 7 steps (adopted 2026-10-18)**
- The sidebar section "This cycle" is a two-level stepper. Each phase is a header with a status tile (green check when done, dark tile with its number when current, grey when later) and a one-line hint. Its steps hang under it on a vertical line.
  - **Learn** (What the survey says): 1 Read the results → Results screen.
  - **Meet** (Talk with the team): 2 Plan the meeting → Conversation Kit; 3 Invite the team → Invite screen (Demo 1); 4 Gather input → Input screen (Demo 1).
  - **Commit** (Agree on actions): 5 Record what was agreed → After the Meeting screen.
  - **Fulfill** (Follow through): 6 Track actions → Track screen (Demo 1); 7 Review and decide → Review screen.
- Each phase is collapsible (`<details>` / `st.expander`, or a custom component). The phase that holds the current step, and the phase of the page you are on, start open. All other phases start collapsed into one row: the status tile, the phase name, its hint and a chevron. Phases still to come also show "N steps". An "Open all" button at the top of the section expands every phase. Collapsing changes nothing but the view.
- Step dots: green check when done; green ring with the number when current (the page you are on gets a green background, otherwise a "Now" tag); grey ring when later; dashed ring, grey text and a "Demo 1" tag for steps not built yet. Demo 1 steps are plain text, not links, and are never shown as done.
- Workflow screens show "Step N of 7 · <Phase>" in their pill: Results 1, Kit 2, Meeting 5, Review 7. Page headings stay task-based.
- Progress shown in the sidebar comes from `cycles.step`. These are display labels only; SPEC step values and button rules do not change. Steps 3, 4 and 6 add no new `cycles.step` values in Demo 0.

**K. Demo 1 screens: steps 3, 4 and 6 (simplified 2026-10-18)**
Same pattern as the other workflow screens, kept short: 2 to 3 task cards, and details behind "See …" links.
- **3 · Invite the team.**
  - Choose a date and time with ordinary inputs: Date, Start, Length (15/30/45/60 min), Where. Under them, one line "N of 21 people are free then".
  - Send the invitation: a one-box preview of subject, time, place and the first line of the message, with "Edit message". The message is an AI draft and contains no scores.
  - Follow up on replies: count, a neutral stacked bar, "Remind the N", and "See everyone's reply" collapsed.
- **4 · Gather input.**
  - Open the anonymous form: one line of settings, with "Change settings" and "Preview what the team sees".
  - Bring the team's input to the meeting: response count, vote bars (neutral colours), the top 3 questions as checkboxes, "See all N questions", and "Add to the meeting kit".
  - Privacy as before: questions show only once 5 or more are in, with no identity and no timestamps. Votes are stored as counts.
- **6 · Track actions.**
  - One card: a small ring, "1 of 3 done · 1 in progress", the Q item and the review countdown.
  - One row per commitment: Q pill, action, owner, due countdown, a status segmented control, and a bell button for a reminder.
  - Reminders on one line of chips.

**L. Button colours (2026-10-18)**
- **Exactly one filled green button per screen**: the main forward action in the sticky bottom bar.
- Every other action is secondary:
  - green outline (#007A3D text and border on white) for a recommended action inside a card, such as "Remind the 3" or "Add to the meeting kit";
  - grey outline for everything else.
- The bottom bar always moves to the next step of the loop, and its label names that step:
  1. Results → "Prepare the conversation"
  2. Kit → "Invite the team"
  3. Invite → "Open the pre-meeting form"
  4. Input → "Go to meeting notes"
  5. Notes → "Check the commitments"; Commitments → "Confirm meeting record"
  6. Track → "Open the review"
  7. Review → "Confirm review"
- Green in status controls ("Done") and change chips (rose) is status colour, not an action. It never appears on a button that only navigates.

**M. Fulfill: Track and Review, no repeated content (2026-10-18)**
- **6 · Track** is the only place with the progress ring, due countdowns, status controls and reminders. The manager uses it alone, often, between the meeting and the review.
- **7 · Review** does not repeat any of that. Task 1, "Confirm the statuses with the team", is a compact list: commitment and owner, "Tracked" status (read from step 6), an arrow, and a "Team confirms" select (Done / Partly / Not done), pre-filled from the tracked value. The note says "Change one only if the team sees it differently", and there is a link "Open the tracker".
  - Then come the two questions, the evidence (collapsed) and the AI summary (collapsed). Confirming writes the record, and the team-confirmed status becomes the official status.

**N. Consistency fixes after the design review (2026-10-18)**
- **Colour means change only.** Q item pills are neutral (charcoal text on #EEEFEC). The one exception is a decline-flag item, which stays red.
  - "Strength" and "Opportunity" are written as neutral text labels.
  - Result cards have a grey top edge (red only for the flagged item).
  - Agenda times and the agenda bar are greys.
  - Percentile bands (High, Middle, Low) are plain text.
  - Green, yellow and red are used only for change and status.
- **The Dashboard does not repeat the tracker.** Its banner points to the current step. Between the meeting and the review the banner reads "Keep the N commitments on Qxx moving", with the next due item and an "Open the tracker" button. The action section is one line: a small ring, counts, the next due item and "See all actions".
- **Kit shows where the team's questions will appear.** A dashed slot reads "Questions from the team · none yet. They arrive in step 4 …". Added questions are marked "From the team".
- **Sample timeline.**
  - Cycle 1 closed on 2026-10-01 (New focus).
  - Cycle 2: results read early October; invitation 2026-10-08; form opens 2026-10-12; meeting 2026-10-14; first review 2026-11-13.
- **Minimum text size is 12 px**, including tags such as "D1", "Now" and "Demo 1".

**O. Team decisions, 2026-10-18 (these override earlier sections where they differ)**
1. **Demo 0 scope** is steps 1, 2, 5 (notes and commitments), 6 (Track) and 7 (Review), plus Dashboard, Survey overview, Score record and Decision history.
   - Step 6 is in Demo 0 with in-app status updates and in-app reminder previews only; nothing is sent.
   - Steps 3 (Invite) and 4 (Gather input) are Demo 1 concepts: shown on the canvas, not built.
   - No audio or video upload and no speech-to-text, in any demo for now.
2. **Sidebar:** steps 3 and 4 are visible but not links. They have a dashed number, grey text and a "Soon" tag (tooltip "Coming in Demo 1"). They are never counted as done.
   - On the Demo 1 concept boards themselves, the current step carries a "Concept" tag.
   - The Kit's next-step bar goes straight to step 5: "Record the meeting".
3. **Users:** Demo 0 has one role, the manager. Team members never sign in; they appear only as owner names on commitments. Any later team-facing feature (invites, anonymous form, reminders to owners) reaches them by email or one-time link, with no account. Record this in SPEC as a non-goal for Demo 0.
4. **Results** has no 12-item table. After the three picks it shows one line: "Overall 4.47 ▲0.08 · 70th percentile. See all 12 items in the Score record."

**SPEC additions these decisions imply (to confirm):**
- Commitment status can be updated between reviews in step 6. These provisional statuses are stored as drafts. Only "Confirm review" writes the official status (rule M).
- The `cycles.step` values are unchanged. Step 6 is a view of step 4 "waiting for review" in SPEC terms.

## P. Team feedback on the review (2026-10-18, Demo 0)

- Step 7 keeps only the team's own words for the two questions ("Did we do what we said?", "Did it make a difference?"): one text box each. There is **no** Good / Fair / Poor rating or any other scale; the team decided against it (2026-10-18), so the app never turns feedback into a score.

## Q. Several cycles at once, one per question (Demo 1 concept, not built in Demo 0)

Canvas row "Demo 1 concept · several cycles at once". Demo 0 keeps SPEC's one active cycle per team; these boards show where the UI goes next.
- **Unit:** one cycle per Q12 question. Each cycle has its own meeting, commitments, review dates and goal. Up to 3 run at once (the ranking gives one strength and two opportunities). Starting a cycle is the manager's choice; the assistant never starts one.
- **Sidebar:** "This cycle" becomes "Cycles · N running" with a "+ Start" outline button. Each running cycle is a card: Q pill, short item name, a 7-segment step bar (done green, current dark, later grey) and "Step n of 7 · step name". The selected cycle expands to its 7 steps. Closed cycles sit under a collapsed "Closed cycles (n)".
- **Dashboard** (`MultiDashboard`): one "Your next step · across all cycles" hero (the single filled green button); "Running cycles · 2 of 3" as one card per cycle (step bar, commitments ring, next date, review date, outline "Open" link) plus a dashed slot "One more cycle is possible"; "Coming up, all cycles" (date-sorted list with Q pills); "Cycles over time" lanes, one lane per question, grey closed bars and green running bars with a Today line.
- **Survey overview** (`MultiOverview`): "Where each question is" table, grouped by level: item pill, question text (with "Strength / Opportunity this survey" and past cycles as small text), 2026 mean, change chip, and a **Cycle** column: "Running · step n of 7" with a mini step bar linking to that cycle, or "Not in a cycle". Filter pills All / In a cycle / Not in a cycle. The default 5-panel view stays; its item cards show the same cycle tag.
- **Decision history:** groups cycles by question, so parallel cycles read as lanes, not one sequence.
- **SPEC changes this needs (Demo 1):** `cycles` gains `item_id`; "one active cycle per team" becomes "one active cycle per team and question, at most 3"; the session gains a selected cycle; every action in 5.2 acts on the selected cycle.

## R. Clearer steps 1, 2 and 5 (2026-10-18, Demo 0)

These replace the earlier descriptions of the same screens.
- **Step 1, Results**
  - "Why these three?" is a toggle (open by default) with a 4-step line, "How they are picked": rank by score → rank by percentile → average the two ranks → best = strength, two lowest = opportunities. Under it, one row per pick: role pill, item, a short headline ("The best of the 12.", "The lowest of the 12.", "The second lowest.") and one plain line about ties ("Tied with Q10. Q03 wins because Q01 to Q06 win ties."). Last line: "The business goal and the drop in Q02 never change the picks."
  - The overall line is now a card, "Overall 4.47 ▲0.08 · 70th percentile", with a "Show all 12 items" toggle. It expands **in place** into a compact two-column list grouped by level: item pill, short name, 2026 mean, change chip, percentile, and the role under the three picks. No navigation; the Score record link sits in the footnote for trends.
  - The next-step button is "Plan the meeting".
- **Step 2, Plan the meeting**: one page with a 3-part stepper (clickable): **1 Choose topics → 2 Check the kit → 3 Get ready**. Only one part shows at a time.
  1. Three checkbox cards (Q03, Q02, Q06, all ticked), meeting length, and a line confirming the carried-over Cycle 1 commitment. Bar button: "Create the kit" (runs `generate_kit`).
  2. The kit in **side tabs** on the left: Agenda, Questions to ask, For you before, Last time on Q02, Gallup guidance. Every line has an "Edit" button that turns it into a text box with Save / Cancel in place (Save = "Save kit edits"). "Regenerate" is a grey outline button. Bar: "Back" and "The kit looks right".
  3. A short checklist: meeting date, "Print kit" (outline), and what to do during the meeting. Bar: "Back to the kit" and "After the meeting: record it" → step 5.
- **Step 5, Record what the team decided**: **one page with two side tabs** on the left, "Meeting notes" (status "Organized") and "Commitments" (status "3 to check"). Switching tabs never leaves the page. Tab 1 holds the input choice (type or paste / upload a document, switching in place) and the AI extract; its bar button "Check the commitments" switches to tab 2. Tab 2 holds the commitments table, plan check and first review date; its bar has "Save draft" and "Confirm meeting record". The separate commitments screen is gone.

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
