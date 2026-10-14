# UI reference (from the team's desktop design canvas)

Use this as the look for both the mockup and the real Streamlit app. Streamlit cannot match it pixel for pixel; keep the structure, colours and type, and use `st.markdown` with small inline CSS only where Streamlit's defaults get in the way.

## Layout (1440 px desktop)

| region | width | content |
| --- | --- | --- |
| Left sidebar (dark) | about 220 px | Product name; "Dashboard"; "This cycle" with the four screens as workflow steps: 1 Results (set goal, read results), 2 Conversation kit, 3 After the meeting, 4 Review. Each shows done (green check), current (filled), upcoming (outline). Then "Records": "Score record", "Decision history". Footer: "Synthetic demo data. No real people, teams or Gallup client data." |
| Top bar (white) | full | Team selector, short context ("2026 survey, 18 of 21 responded" or "Goal: turnover rate"), pill "Synthetic demo data" on the right |
| Main column | flexible | The screen's content, top to bottom in the order the manager works. One primary button at the end leads to the next screen. |
| Right panel (white) | about 300 px | Screens 1–2: chat ("Ask about these results" / "Adjust the kit"). Screens 3–4: Action assistant buttons plus chat |

## Colours

| token | hex | use |
| --- | --- | --- |
| ground | #EEF1EC | page background |
| surface | #FFFFFF | panels, tables |
| ink | #1B2430 | text, sidebar background |
| muted | #5A6573 | secondary text |
| line | #D6DCD4 | borders |
| action | #3B4BA0 | primary buttons, links, current step |
| strength / High | #2F7D5B on #DDEFE4 | strength card, High band |
| Middle | #6B4E00 on #FFF3D6 | Middle band, partly done |
| decline / Low | #B3261E (text #8A1C16) on #FBE3E0 | Decline Indicator, Low band, opportunity 1 |

Colour never carries meaning alone: every band shows its number and label ("55th Middle").

## Type

- Interface: Schibsted Grotesk (Google Fonts), tabular numbers.
- Q12 statements, meeting notes and team quotes: Newsreader (serif), so the employees' voice looks different from system text.
- Sentence case everywhere. No all-caps labels.

## Screen specifics

0. **Dashboard (home, opens first)** — dark banner saying where the manager is in the cycle with one button to continue; "Overall engagement, Q01 to Q12" (current mean, change, percentile, line chart across all surveys with n under each year); "Need levels" table (score, change, lowest item; Basic needs highlighted when it drops); three small panels: response (n of invited, response rate), goal KPI by year (bars, "for reference only; not evidence of cause"), commitments (done vs still open from earlier cycles); a strip "Picked for this cycle" with the three items; footer note that the page covers one team only, with no cross-team comparison and no splits by people. Read-only; code computes everything; no model call.
5. **Score record** — one table of every survey for this team: rows Q01–Q12 grouped by level plus an Overall row and Q00; columns per survey year with n, change since the previous survey, a small trend line, current percentile; toggle Means / Percentiles; "Download CSV". Below it, business results by year with the current goal marked. Below-threshold years show "Results hidden". Read-only.
6. **Decision history** — a vertical timeline, newest cycle first. Each cycle: goal and starting value, items picked / chosen, team quotes, commitments with status, each review with the three kinds of evidence (frozen values), decisions with dates, record version info, buttons "Show versions" and "Edit confirmed record". Filter by item.

1. **Results** — goal bar; heading "What to talk about with your team" with overall mean, change and percentile in one line; the three picks as one band with three columns (coloured top edge: green strength, red and ochre opportunities); "All twelve items, by need level" grouped Basic needs → Individual contribution → Teamwork → Growth, then Q00; each row has a small dot line (hollow = previous survey, filled = now, scale 3.5–5); Synthetic Benchmark note under the table.
2. **Conversation kit** — focus-item chips and length selector; agenda with a proportional time bar; "For you, before the meeting" (manager self-reflection, only for manager-driven items) beside "Questions for the team"; Gallup guidance (quotes with source); "Last time on Q02" from decision history; buttons "Print kit", "Save kit edits", "I've had the meeting".
3. **After the meeting** — notes on the left (serif), organized result on the right: team quotes, commitments table with owner chips ("You" vs team member), plan check with a manager-vs-team ownership bar; bottom bar with first review date, "Save draft", "Confirm meeting record".
4. **Review** — status per commitment as a three-way segmented control (Done / Partly / Not done); the two questions side by side; three kinds of evidence in one panel ("What we did", "What the team noticed", goal KPI before / now with "For reference only; not evidence of cause."); summary; four next-step buttons.
