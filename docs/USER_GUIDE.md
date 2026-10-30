# Using EnvolAI: a guide for managers

EnvolAI turns insights into meaningful action. This guide is for the person using the app: a manager preparing a State of the Team conversation with their team.
It follows the screens in order and says what each button does, what the AI writes, and what only you can confirm.
All data in the demo is synthetic.

## Ground rules

1. **One team at a time.** The app shows only the team selected at the top. It never shows other teams or individual
   people's answers. Results are hidden when fewer than 4 people responded.
2. **Code computes, AI writes.** Every number, ranking and status comes from code. The AI only writes wording: card
   explanations, the meeting kit, organized notes, the review summary and chat answers. Anything it writes is
   marked "AI draft", "AI-generated" or "AI suggestion".
3. **Nothing is a record until you confirm it.** Drafts can be redone. "Confirm meeting record" and "Confirm review"
   write records that are never overwritten.
4. **AI suggestions need your decision.** Each "AI suggestion" (a commitment, a due date or the first review date)
   has Accept / Remove. You cannot confirm while one is left open.
5. **Names stay private.** Names on the team list become "Team member" before anything reaches the AI. If the AI
   spots another word that may be a name, the notes screen asks you to check it.
6. **Nothing is sent.** Reminders are previews inside the app. No email or calendar message leaves it.
7. **The data can't say why.** The app never explains why a score changed and never says an action caused a change.
   Your team is the best source for that: ask them in the meeting.

## The seven steps

| step | screen | what you do | what you get |
| --- | --- | --- | --- |
| 1 | Read the results | Choose the business goal this cycle supports, then **Set goal** | This cycle's three items: one strength and two opportunities (picked by the ranking rule, not by the goal), with "Why these three?" |
| 2 | Plan the meeting | Tick one or two opportunities (the strength is always in), choose 20 / 30 / 45 / 60 minutes, **Create the kit** | An agenda, questions marked "Gallup" (with document and page) or "Project-authored", "For you, before" when a topic depends mainly on you, "Last time on…", and Gallup guidance with sources |
| 3 (optional) | Invite the team | Pick date, start time, length and place; **Draft the invitation** (or write it); **Send invitation** | Simulated free/busy ("64 of 72 people are free"), an invitation with no survey numbers, simulated replies and a **Remind** button. Nothing is sent |
| 4 (optional) | Gather input | **Open the form** (it closes at the meeting); share the team's form link; optionally **Add 5 sample answers (demo)** | Votes on where to start and the team's questions, shown only from 4 answers, in random order and without names; **Group into themes** (AI draft); **Add chosen questions to the kit** puts them under "Questions from the team" |
| 5 | Record what was agreed | Paste or upload the notes (.txt or .pdf, 2 MB max), **Organize notes**, then check the commitments: 1–3 focus items, an item and an owner for each commitment, due dates, first review date. **Confirm meeting record** | Key points, the team's words quoted exactly, draft commitments and a plan check (warnings only) |
| 6 | Track actions | Set Not started / In progress / Done as work moves; switch reminders on or off | Progress, days to the review and reminder previews |
| 7 | Review and decide | **Open the review** from step 6, confirm each status with the team, click Yes / Partially / No for the two questions, optionally **Draft review summary**, then **Confirm review** | The evidence side by side (statuses, the team's answers, the goal's next value) and a read-only review record |

The team's form (step 4) is a separate page without the app's menus: `/form?team=…`. Team members answer there
anonymously; it never shows other people's answers. Step 2's "Get ready" part links to steps 3 and 4.

## After the review

After **Confirm review**, step 7 shows "What next?" at the top:

- **Keep going**: the same commitments continue for another round. You go back to step 6; the next check-in is the
  review date + 30 days.
- **New focus**: closes this cycle and starts the next one at step 1 with the same goal.
- **Change goal**: on step 1; "No, start a new cycle" closes this cycle the same way.

After New focus or Change goal "No", step 1 shows "Still open from Cycle n": for each unfinished commitment choose
**Bring it** (it goes into the kit's "Last time" and the meeting draft), **Close it** (with a reason) or **Decide
later**. Adjust the plan is marked "Soon".

## Moving between steps

The sidebar shows every step. A step opens only when the work before it exists, and a finished step becomes
read-only, so nothing can be changed out of order:

| step | opens when | becomes read-only when |
| --- | --- | --- |
| 1 Read the results | always | never (Change goal stays available) |
| 2 Plan the meeting | the goal is set | the meeting record is confirmed (you can still read and print the kit) |
| 3 Invite the team, 4 Gather input (optional) | the kit exists | the meeting record is confirmed (the form also closes on its date) |
| 5 Record what was agreed | the goal is set | the meeting record is confirmed (the page then shows the confirmed record) |
| 6 Track actions | the meeting record is confirmed | the review is confirmed |
| 7 Review and decide | the meeting record is confirmed | the review is confirmed |

- A step that is not open yet shows a lock in the sidebar. Opening it shows what to finish first and a button to go there.
- Steps 3 and 4 are optional: step 5 never waits for them.
- On steps 5 and 7, changes you have not saved are kept when a button is blocked. Leaving the page or switching
  team asks first ("Leave without saving?").

## Printing the kit

Step 2, part 3, **Print kit** prints the kit only: agenda, questions with their sources, "For you, before", "Last
time", questions from the team and Gallup guidance. The app's menus and buttons are left out.

## When a button says "First, …"

The app checks the order of the work. A blocked button tells you what is missing and, when it is on another screen,
gives a "Go to" link. The most common ones:

| message | what to do |
| --- | --- |
| First, set a Business Goal. | Step 1: choose a goal and click Set goal. |
| First, tick one or two opportunities to talk about. | Step 2: tick one or two opportunities (not the same one twice). |
| First, choose one to three focus items the team will work on. | Step 5: pick 1–3 of this cycle's three items. |
| First, link each commitment to one of the focus items. | Step 5: give each new commitment one of the focus items. |
| First, accept or remove each AI suggestion. | Step 5: Accept or Remove every "AI suggestion" chip, including suggested dates. |
| First, record both of the team's answers. | Step 7: click an answer for both questions. |

A missing owner or due date only warns. Owners get reminders only when the commitment has an owner and a due date.

## The Ask panel (chat)

- Ask about this team's results, this cycle's items, commitments and earlier decisions, or what the Gallup handouts
  say. Answers are short, marked "AI-generated", and list their sources (data page, or Gallup document and page).
- It can show a small table when you ask for one ("Show me Q07 over the years in a table").
- It cannot change a page, the kit or a record. When you need another screen, it offers a "Go to" button.
- It will not guess why scores changed, name or single out people, discuss other teams or predict.
- Limits: 15 messages per hour and 60 per team per day. When the AI is unavailable, every page still works; only
  AI drafts fall back to templates.

## Demo controls

- **Team** (top bar): switch between the 38 synthetic teams. Each team keeps its own cycle.
- **Demo date** (bottom left): moves "today" forward to show reminders, overdue items and the next survey. It can
  only move forward.
