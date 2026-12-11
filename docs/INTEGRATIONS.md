# Integrations: EnvolAI in a manager's working week

Judges' feedback (2026-11-16): make EnvolAI part of managers' daily tools, and show how integrations cut
administrative work. This page says what is built and what is planned, so the presentation claims only what runs.

## Built (no account is connected)

| what | where | admin work it removes |
| --- | --- | --- |
| Calendar file (.ics) with the team conversation, the review date and every commitment's due date | Step 6, **Add to calendar** (`backend/core/calendar_export.py`) | typing each date into Outlook or Google Calendar by hand |
| The plan as a short message for Teams or Slack | Step 6, **Copy as message** | writing the follow-up message after the meeting |
| Team members answer on their own phone or laptop, without an account | Step 4 form (`/form`), step 7 team check (`/check`) | collecting questions and status updates one by one |
| Invitation and reminder, opened ready to send in the manager's own email app; the meeting as a calendar file | Step 3, **Send from my email app** (the manager presses send) | drafting the invitation and chasing the commitments |

Both exports hold no owner names (AGENTS rule 20) and no survey numbers.

## Planned (needs the organization's approval and a sign-in to its tools)

| integration | what the manager would see | needs |
| --- | --- | --- |
| Calendar (Microsoft 365 / Google) | free times for the whole team when picking the meeting; the invitation sent from their own calendar | OAuth consent by IT; read free/busy only |
| Teams / Slack | the reminders and the team check link posted in the team's channel; a weekly "what is due" note to the manager | a bot installed by IT; no survey data in messages |
| Single sign-on | the manager's company account signs in and is linked to their team automatically (replaces the demo accounts) | the HR system's manager-to-team list |

What stays the same in every case: survey numbers come from code, model output is only a draft, names never reach a
model, and nothing is sent without the manager pressing the button.
