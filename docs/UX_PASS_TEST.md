# UX pass test (2026-11-16)

The test from the UX review: a tired manager who reads no explanatory text must, on every page,
(a) get the page's point in 5 seconds, (b) know what to do in 10 seconds, (c) find the next step from visual cues
alone, (d) find the right place without text guidance.

How it was run: the built-in browser, signed in as the demo presenter, each page at desktop width (1280 px) and phone
width (375 px). Teams used: Support Center - Evening (step 1), Support Center - Day (step 5), Brand & Communications
(kit, steps 3, 4, 6, 7, history, summary; walked to step 7 with the no-AI path, so no model was called), User Research
& Design (the messy case: 3 of 7 answered, results hidden). Every page was also checked for horizontal scroll at
375 px (none).

## Result after the fixes

| page | (a) point in 5 s | (b) what to do in 10 s | (c) next step by look | (d) right place | 375 px | what decides it |
| --- | --- | --- | --- | --- | --- | --- |
| Home | pass | pass | pass | pass | pass | Dark "Your next step" banner with one green button; Q12 results card with the 12-item colour strip; who-sees-what line |
| Home, results hidden | pass | pass | pass | pass | pass | Banner says the survey had too few answers and points to Decision history instead of "Read the results" |
| Step 1 Read the results | pass | pass | pass | pass | pass | The three cards are the focal point; amber = room to grow, green = strength; ranks folded in "How were these three picked?" |
| Step 2 Plan the meeting | pass | pass | pass | pass | pass | Kit at a glance: open with, three questions, time, Meeting mode; the full kit folded |
| Step 3 Invite the team | pass | pass | pass | pass | pass | "The invitation is written for you"; one green Send button; calendar file after sending |
| Step 4 Gather input | pass | pass | pass | pass | pass | "Give it 2–3 days; answers show once 4 people reply"; link and paste-ready message for Teams or Slack |
| Step 5 Organize the notes | pass | pass | pass | pass | pass | Two screens with a top progress header; kit questions folded; AI asked once, before any button |
| Step 5 Confirm the commitments | pass | pass | pass | pass | pass | At 375 px each commitment is a labelled card (Item, Action, Owner, Due) |
| Step 6 Track actions | pass | pass | pass | pass | pass | "x of y done" ring; calendar file with reminders as a button |
| Step 7 Check in with the team | pass | pass | pass | pass | pass | "1 of 3 commitments done" at the top; team check link and message; one items strip |
| Decision history | pass | pass | pass | pass | pass | Opens with "What we promised" and "x of y done"; link to the cycle summary |
| Cycle summary | pass | pass | pass | pass | pass | One printable page: goal path, promises with status, the team's two answers |
| About | pass | n/a | pass | pass | pass | Who sees what, what the AI does, what is simulated, data limits, how the effect is tracked |
| Chat (Ask) | pass | pass | pass | pass | pass | "Try asking" with three questions for the current page; a fixed "can't answer" links to the results and the plan |

## Every SPEC 15 feature (same day, Brand & Communications with two active cycles)

| page | checked | 375 px |
| --- | --- | --- |
| Home | "2 active cycles" list: each with its focus items and next step, Switch to this cycle, Start another cycle | pass |
| Sidebar | "Working on" switcher appears with two cycles | desktop only (Home has the list on phones) |
| Step 3 | Send from my email app; scheduling-assistant hint replaces the made-up free/busy count; preview text updated | pass |
| Step 5 | Item list offers "For … (cycle 1)"; an item focused in another cycle shows "focus of cycle 1"; confirm put each row in its cycle | pass |
| Step 6 | Move the review: the date moved to 2026-11-27 | pass |
| Step 7 | Change the plan beside Keep going and Finish; it went back to step 2 and step 5 opened on the current plan | pass |
| Decision history | Edit the meeting record only on the cycle being worked on; "Active · working on" tag | pass |
| Is the app working? | three measures, "Simulated demo data", demo presenter only | pass |

Fixed during this check: step 5 opened on the last round's draft after Change the plan; the edit buttons showed on every
active cycle; the step 3 preview still described made-up replies.

## Failures found and fixed during the test

| page | failure | fix |
| --- | --- | --- |
| Step 1 | The goal path and the step map looked like two identical rows of boxes (c) | Goal path is now a one-line grey strip |
| Step 1 | Card text still said "combined rank … percentile rank 2.5 of 12" (a) | Plain line on the card; the ranked reason moved into the folded explanation |
| Step 1 | "Opportunity" pill was red, reading as bad | Amber, like the card frame |
| Step 2 | Header repeated the minutes and items shown in the glance (9) | Removed; bar text now "Read the three questions" |
| Step 4 | Two filled green buttons (Open the form, Go to step 5) (c) | Bar button is plain until the form is open |
| Step 5 | Eight kit questions pushed "Add the meeting" off screen (b) | Questions folded |
| Step 6 | Calendar link was small text (the reason to come back) | A button: "Add the due dates to my calendar, with reminders" |
| Step 7 | The items to improve were shown twice (goal path and an items row) (9) | Items row removed (and its now unused component deleted) |
| Decision history | At 375 px the page was 431 px wide and promise text was squeezed into a narrow column | Donut legend notes wrap; promise rows wrap the date and status under the text |
| About | Server error: a client link used in a server page | Page marked as a client component |
| About | A file path shown to the manager | Plain sentence about planned integrations |
| Home, results hidden | Banner said "Read the results" though results were hidden; "See earlier results" led to an empty page | Own banner for hidden results, pointing to Decision history |

## Not covered by this run

- Chat answers were not sent (no model calls in this test); only the empty state and suggestions were checked.
- The kit and notes were not regenerated (saved drafts were used).
- QR codes for the form and team check links: left out by the owner's decision (2026-11-16), since they would need
  a new front-end dependency (AGENTS rule 13). The paste-ready message and copy link cover sharing.
- The score record still hides every year when the latest survey is hidden (the messy team's earlier years are not
  shown there).
