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
6. **The app sends nothing itself.** Invitations and their reminders open in your own email app, and you press send.
   Commitment reminders are previews inside the app. Meetings and due dates download as calendar files.
7. **The data can't say why.** The app never explains why a score changed and never says an action caused a change.
   Your team is the best source for that: ask them in the meeting.

## The seven steps

| step | screen | what you do | what you get |
| --- | --- | --- | --- |
| 1 | Read the results | Choose the business goal this cycle supports, then **Set goal** | This cycle's three items: one strength and two opportunities (picked by the ranking rule, not by the goal), with "Why these three?" |
| 2 | Plan the meeting | Tick one or two opportunities; the strength opens the meeting unless you untick it, choose 20 / 30 / 45 / 60 minutes, **Create the kit** | An agenda, questions marked "Gallup" (with document and page) or "Written by the app", "For you, before" when a topic depends mainly on you, "Last time on…" with an "Ask the team" follow-up question on each earlier decision, and Gallup guidance with sources. Don't like some of it? Tick those items and click **↻ Regenerate n chosen**, or **↻ Regenerate this part**; **Regenerate all** redoes the whole kit |
| 3 (optional) | Invite the team | Pick date, start time, length and place; **Draft the invitation** (or write it); **Send from my email app** | Your email app opens with the invitation (no survey numbers) and the meeting downloads as a calendar file. Add the team and send. Enter the reply counts you see in your calendar; **Send a reminder from my email app** |
| 4 (optional) | Gather input | **Open the form** (it closes at the meeting); share the team's form link; **See the form as the team sees it** opens it in a new tab | Votes on where to start and the team's questions, shown only from 4 answers, in random order and without names; **Group by topic (AI)**; tick questions and **Add to the meeting** puts them under "Questions from the team" |
| 5 | Record what was agreed | Paste or upload the notes (.txt or .pdf, 2 MB max), **Organize notes** (a second time it asks before replacing the draft), edit or remove key points and remove quotes you don't want, then check the commitments (beside **First review**: Your date, which always stays; From the notes; or Default: 30 days after the meeting): 1–3 focus items, an item and an owner for each commitment, due dates, first review date. **Confirm meeting record** | Key points, the team's words quoted exactly, draft commitments and a plan check (warnings only) |
| 6 | Track actions | Set Not started / In progress / Done as work moves; switch reminders on or off; **Open the review** when it is time | Progress, days to the review and reminder previews |
| 7 | Review and decide | Confirm each status with the team (**We agree**). Send the two questions to the team (**Open the survey**, then **Send the link**) or choose 1 to 5 yourself from what the team said in the meeting. Look at the evidence, optionally **Draft review summary**, then **Confirm review** | The team's average from 4 answers on, also while the survey is open; the evidence side by side (statuses, the team's answers, the goal's next value) and a read-only review record. Confirming records the average and closes the survey |

The team's form (step 4) is a separate page without the app's menus: `/form?team=…`. Team members answer there
anonymously; it never shows other people's answers. The step 7 survey is a page of the same kind: `/check?team=…`. Step 2's "Get ready" part links to steps 3 and 4.

## After the review

After **Confirm review**, every step shows as done. The bar at the bottom of step 7 asks whether the team's commitments are done and offers:

- **Finish this cycle**: closes this cycle and starts the next one at step 1 with the same goal.
- **Keep going**: the same commitments continue for another round. You go back to step 6; the next check-in is the
  review date + 30 days.

To change the business goal instead, use **Change goal** on step 1; "No, start a new cycle" closes this cycle the same way.

After Finish this cycle or Change goal "No", step 1 shows "Still open from Cycle n": for each unfinished commitment choose
**Bring it** (it goes into the kit's "Last time" and the meeting draft), **Close it** (with a reason) or **Decide
later**.

- **Change the plan** (Adjust the plan): this review is saved and you go back to step 2 to plan another meeting. The
  commitments come with you into step 5: keep, change, drop or add to them. A changed commitment keeps its progress.

## Several cycles

Most teams work on one cycle at a time. For a different topic, **Start another cycle** on Home (at most 3 active).
Home lists every active cycle with its next step; switch with **Switch to this cycle** (or the "Working on" list in the
sidebar). Switching changes nothing in either cycle. An item can be a focus item of one active cycle only. In step 5, a
commitment can go to another active cycle whose meeting is recorded: pick its item under "For …" in the Item list.
When you close a cycle, choose whether unfinished commitments go to a new cycle or to another active one.

## Chat can do more than answer

Ask the assistant to change the kit ("make it 20 minutes", "add a question about being heard"): it writes a new kit
draft on step 2 for you to check. On steps 6 and 7, ask for help with a stuck commitment, preparing the review, or an
update for the team: it answers and gives two or three options to take back to the team.

## Cycle names

Each cycle has a name, so you can tell them apart: by default the month it started and its focus items (before the
meeting, its goal), for example "Oct 2026 · Q01 Expectations, Q11 Progress". On Decision history, **Rename** gives it
your own name; saving an empty name goes back to the default. A cycle shows on Decision history once its meeting record
is confirmed.

## Ending a cycle early

Once a goal is set, **Close or delete this cycle** is on Home and in the sidebar, at any step:

- **Close this cycle** asks why, keeps everything you confirmed in Decision history, and starts the next cycle at step 1
  with the same goal. You can change the goal there. Unfinished commitments wait on step 1, as after a review.
- **Delete this cycle** removes it from the app: its goal, kit, notes, commitments and review leave Decision history and
  chat, and you start again by setting a goal. This cannot be undone in the app. Commitments it brought in from an earlier
  cycle are not lost: they wait on step 1 of the next cycle. The records stay in the database and are never shown again.

## Moving between steps

Every step is always in one of three states:

- **Not reached yet: a preview.** The sidebar shows a lock. The page says what the step is for and shows example content,
  so you can see what is ahead. Nothing on it can be used, and one button takes you to the work that opens it.
- **The current step.** You can change it.
- **Finished: read-only.** What was decided stays visible. Where a change is possible, a button lets you edit it.

| step | opens when | becomes read-only when | to change it afterwards |
| --- | --- | --- | --- |
| 1 Read the results | always | the goal is set | **Change goal** |
| 2 Plan the meeting | the goal is set | the notes are organized (you can still read and print the kit) | **Edit the kit** |
| 3 Invite the team, 4 Gather input (optional) | the kit exists | the meeting record is confirmed (the form also closes on its date) | not possible: the meeting has happened |
| 5 Record what was agreed | the kit exists | the meeting record is confirmed | **Edit the meeting record** |
| 6 Track actions | the meeting record is confirmed | you open the review | **Edit the statuses** |
| 7 Review and decide | you open the review from step 6 | the review is confirmed | **Edit the review** |

Steps 3 and 4 are optional: step 5 never waits for them.

### When you change a finished step

The app tells you what will happen and asks first. The later steps lock until you confirm the step again, so they can
never show something older than the step before them.

- **Edit the meeting record:** steps 6 and 7 lock. When you confirm, an unchanged commitment stays as it is, a changed
  one keeps its progress, a removed one is retired and a new one starts at Not started. Reminders update. If the review
  had been opened, open and confirm it again: your answers and summary are kept. **Cancel, keep it as it was** returns
  you to where you were.
- **Edit the statuses:** step 7 locks. When you open the review again, it takes the new statuses and keeps your answers
  and summary. If the statuses changed, the summary is marked for a second look. You then confirm the review again.
- **Edit the review:** What next locks. The confirmed review stands until you confirm the new version, and **Cancel, keep
  it as it was** keeps it unchanged.
- **Edit the kit:** nothing else moves, because nothing depends on the kit after the meeting. Questions from the team stay
  in the new kit. If its length or topics no longer match a sent invitation or the form's votes, those steps say so.
- **Change goal:** the cards are rewritten at once. The kit and an open review are marked for a second look; a confirmed
  review keeps the values it was confirmed with.

Records are never overwritten: each change is a new version, and earlier versions stay in the history. After **Keep
going**, an earlier round's review stays as it was. A closed cycle can no longer be changed.

Something marked for a second look shows a yellow dot in the sidebar and a notice on its step. On steps 5 and 7, changes
you have not saved are kept when a button is blocked. Leaving the page or switching team asks first ("Leave without
saving?").

## Action tracking on Decision history

The donut counts the commitments of every cycle in this app by default, each one once: the current cycle with the
status from step 6, a reviewed or closed cycle with the status the team confirmed at its review. The buttons above it
show one cycle on its own, or the team's earlier records from before the app.

## Printing the kit

Step 2, part 3, **Print kit** prints the kit only: agenda, questions with their sources, "For you, before", "Last
time", questions from the team and Gallup guidance. The app's menus and buttons are left out.

## Finding your way on a step

The sidebar groups the steps into Learn, Meet, Commit and Fulfill and marks where you are. On a step, each part is a
card: a green check when it is done and a green frame on the part to do now. Steps 2 and 5 show their parts as tabs. The
bar at the bottom holds the main button. Statuses use the same
colors everywhere: Done green, In progress amber, Not started grey.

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
| First, record both of the team's answers. | Step 7: choose 1 to 5 for both questions, or wait for 4 survey answers. |

A missing owner or due date only warns. Owners get reminders only when the commitment has an owner and a due date.

## The Ask panel (chat)

- Ask about this team's results, this cycle's items, commitments and earlier decisions, or what the Gallup handouts
  say. Answers are short, marked "AI-generated", and list their sources (data page, or Gallup document and page).
- It can show a small table when you ask for one ("Show me Q07 over the years in a table").
- It cannot change a page or a record; a kit change is a new draft for you to check. When you need another screen, it offers a "Go to" button.
- It will not guess why scores changed, name or single out people, discuss other teams or predict.
- Limits: 15 messages per hour and 60 per team per day. When the AI is unavailable, every page still works; only
  AI drafts fall back to templates.

## Demo controls

- **Sign in**: choose a demo account; there is no password. A manager sees only their own team; **Demo presenter** sees all.
- **Team** (top bar, demo presenter): switch between the 38 synthetic teams. Each team keeps its own cycle.
- **Sample answers** (demo presenter only): "Demo: add 5 sample answers" on steps 4 and 7 stands in for a team.
- **Demo date** (in the account menu, top right): the date follows your computer, so it is right each day. Pick a later date to show
  reminders, overdue items and the next survey. It can only move forward, and it returns to the real date when the
  backend restarts or the real date catches up.
