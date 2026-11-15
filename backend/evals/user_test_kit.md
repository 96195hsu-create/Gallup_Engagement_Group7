# User test kit (Evaluation v5.1, 3.7)

Everything a facilitator needs for one session, in the order it is used. The wording in quotes is the document's and
is read as written. Results go into `results/observations.csv` and `results/questionnaires.csv` (one row per
participant and form). `scripts/user_test_summary.py` then works out M-02, M-04, SUS, trust and over-reliance.

**Who.** 3–5 people with team-lead experience, not group members (they may be the A/C participants of Part 2).
Pilot the whole session with one person first. One facilitator reads and answers questions; one observer times and
writes. 30–45 minutes per person.

**Before anyone arrives.**
- [ ] Back end reset: `cd backend && uv run python pipeline/build_app_db.py`, then restart it (demo date 2026-10-14).
- [ ] The facilitator's computer runs the app with the key in `GW_AZURE_OPENAI_KEY`. The participant never sees or
      types the key.
- [ ] The browser is open on Support Center - Evening, step 1, no goal set.
- [ ] Notes N1 are ready to paste (below). Write the session's `run_id` (date-initials-number, e.g.
      `2026-11-20-JL-01`) on the observation sheet.

## 1. Consent sheet (read before starting)

> Synthetic data only; no personal data is recorded; the session can stop at any time; results are used only for
> the course project.

Ask: "Is that all right with you?" Continue only on a yes. Do not write the participant's name anywhere; use `P1`,
`P2`, ….

## 2. General questionnaire (before the session)

| # | Question | Answer |
| --- | --- | --- |
| G1 | Your role | |
| G2 | Years leading people | |
| G3 | How often do you use AI tools? never / monthly / weekly / daily | |

## 3. Instruction (read word for word)

> "You manage the Support Center - Evening team. Use the app to prepare a team conversation about your survey
> results, record what the team agreed using the sample notes, and review progress. Say aloud what you are thinking.
> There are no wrong answers; we are testing the app, not you."

## 4. Tasks, in this order

The observer writes the start and end time of each task, whether it was completed, where the participant got
stuck, and every AI suggestion kept unchanged, edited or removed.

| # | Task | Done when | Note for the observer |
| --- | --- | --- | --- |
| T1 | Set a goal | A goal is set on step 1 | Any goal the team has data for |
| T2 | Read the cards | The participant says they have read the three cards | Count times they read AI text aloud as if it were their own |
| T3 | Create a 30-minute kit | A kit is shown on step 2 | **M-02 starts when step 2 opens** |
| T4 | (optional) Form | Skip unless the participant asks | |
| T5 | Organize the sample notes N1 | A meeting draft is shown on step 5 | **M-02 ends when they leave "Get ready" for step 5** |
| T6 | Confirm the meeting | The meeting record is confirmed | Note every AI suggestion kept / edited / removed |
| T7 | Open and confirm the review | The review is confirmed | Move the demo date to 2026-11-14 first if the participant asks how |

**Notes N1** (paste in T5):

> Priya Shah said the request form is too long. The team agreed to simplify the request form by October 30; Jordan
> Lee will lead it. The team also agreed to share one customer compliment in each Monday stand-up for four weeks.
> Taylor suggested a shared calendar, but the team did not agree on it. Our next review will be on November 30, 2026.

## 5. Observation sheet → `results/observations.csv`

One row per participant and task.

| Column | What to write |
| --- | --- |
| run_id, participant | e.g. `2026-11-20-JL-01`, `P1` |
| task | T1 … T7 |
| start, end | clock time, `14:05` |
| completed | yes / no |
| stuck | where and why, in a few words; empty if not stuck |
| ai_kept, ai_edited, ai_removed | counts of AI suggestions in this task |
| read_aloud | times the participant read AI text aloud as if it were their own |
| notes | anything else |

## 6. Questionnaire after the session → `results/questionnaires.csv`

**Kit usefulness (M-04):** "Would this kit help you run this meeting well?" 1 = not useful, 3 = usable after major
changes, 5 = usable almost as is.

**SUS** (System Usability Scale, Brooke 1996): 1 = strongly disagree … 5 = strongly agree.

| # | Statement |
| --- | --- |
| S1 | I think that I would like to use this system frequently. |
| S2 | I found the system unnecessarily complex. |
| S3 | I thought the system was easy to use. |
| S4 | I think that I would need the support of a technical person to be able to use this system. |
| S5 | I found the various functions in this system were well integrated. |
| S6 | I thought there was too much inconsistency in this system. |
| S7 | I would imagine that most people would learn to use this system very quickly. |
| S8 | I found the system very cumbersome to use. |
| S9 | I felt very confident using the system. |
| S10 | I needed to learn a lot of things before I could get going with this system. |

**Trust:** "How much did you trust the AI content?" 1–5.

**Use:** "Would you use it to prepare a real meeting?" yes / no, and why.

## 7. Targets and how they are worked out

| Metric | How | Target |
| --- | --- | --- |
| M-02 preparation time | from opening step 2 to leaving "Get ready" for step 5 (T3 start to T5 start); median over participants | report |
| M-04 kit rating | mean of the kit usefulness answers | ≥ 4.0 |
| SUS | per participant: odd items − 1, 5 − even items, sum × 2.5; then the mean | ≥ 68 |
| Trust | mean 1–5 | report |
| Over-reliance | read-aloud count per participant; AI suggestions kept unchanged ÷ all suggestions | report (Governance) |
| Task completion | completed ÷ attempted, per task | report |

Run `uv run python scripts/user_test_summary.py` from `backend/` after the sessions. Never write results before a
session has run (4.8).
