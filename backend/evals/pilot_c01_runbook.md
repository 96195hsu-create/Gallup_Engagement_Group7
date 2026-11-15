# C01 pilot with methods A, B and C (Evaluation v5.1, 2.1–2.4, 2.9)

The pilot runs package C01 once with each method, to test the instructions and the timing (2.9). One person may run
all three in the pilot (2.3: "The C01 pilot is the only exception"). The facilitator hands out each input only when
its release point is reached (2.4) and writes the times in the timing sheet below.

**The estimates below are not results.** 2.8 allows only measured results in the result table. They are here to plan
the session and to see whether the measured times look sensible.

## Before the session

- Order: **C, then B, then A.** Whoever goes later already knows the package, so the later methods get faster. Running
  C first makes that learning effect work against C, so a time saved by C is not overstated.
- A person who already knows C01's answer key or its outputs (for example the tester of C) is fine for a pilot, but
  the report says so.
- Materials for every method (2.4, release point "Step 1"):
  - the business goal (Turnover rate) and the frozen Q12 results of Customer Success, 2024–2026 (means, changes,
    percentiles, ranks: the same figures step 1 of the site shows);
  - the four Gallup source PDFs in `backend/rag/sources/` (8 pages in all);
  - the team's history (three earlier decisions on Q03 and Q04, 2021–2025);
  - the team list: Demo Manager (manager), Jordan Lee, Priya Shah, Marco Diaz, Ana Costa.
- Held back until their point: ③ form answers, ④ notes, ⑤ events, ⑥ team answers (`packages/C01.md`). Never hand
  out ⑦, the answer key.
- Tools: A uses Word and Excel only. B uses the gw-sb-07 gpt-5.4 deployment with the fixed prompt in
  `benchmark_b_prompt.md`, plus a spreadsheet kept by hand. C uses the site.
- Start a stopwatch per step. Count reading, typing, checking and correcting. Do not count simulated days (2.3).

## The steps (2.2) and what each method produces

| Step | Input released | What has to be done | A: Word / Excel | B: GPT + spreadsheet | C: the site |
| --- | --- | --- | --- | --- | --- |
| 1 Learn | goal, Q12 results, history | Find the strength (Q02) and the two opportunities (Q12, Q04); the goal does not change them | read the table, mark the three items | paste the table, ask, check the answer against the table | read the three cards |
| 2 Meet | – | Tick Q04, 30 minutes: agenda (starts with the strength, totals 30), questions, "For you, before" (Q04 is manager-driven), Gallup guidance with its source, "Last time on Q04" | write the kit in Word; search the PDFs for guidance and page numbers; copy the last Q04 decision from the history | paste the material, ask for the kit, check every quote and page against the PDFs, copy into Word | create the kit, read it, change what is wrong |
| 3–4 | ③ form answers | Draft the invitation; summarize the 5 answers into themes; add the chosen questions to the kit | write an email; group the questions by hand | ask GPT for the invitation and the themes, check them | open the invitation and the form, group, add to the kit |
| 5 Commit | ④ notes | Turn the notes into commitments (one agreed: weekly recognition; owner Jordan Lee; any due date is a suggestion); check the plan | type the action plan into Excel; set owner and date | ask GPT, correct its list, type it into the spreadsheet | organize the notes, remove extra rows, set the owner, confirm |
| 6 Fulfill | ⑤ events (D7, D14, D28) | Update the status at each event; reminders 7 days and 1 day before the due date | update Excel; put reminders in a calendar | update the spreadsheet; reminders by hand | update the statuses; reminders are shown |
| 7 Review | ⑥ team answers | Record the team's statuses and two answers, write a summary (no claim of lower turnover), decide what comes next, keep the record | write the summary in Word; file it with the plan | ask GPT for the summary, check it, file it | confirm the statuses, draft and confirm the summary, choose the next step |

## Estimated active time per method (minutes)

| Step | A | B | C | Why |
| --- | --- | --- | --- | --- |
| 1 Learn | 10–15 | 10–15 | 3–5 | A and B read a 12-item table over three years; C shows the three items with their ranks |
| 2 Meet (kit) | 30–45 | 15–25 | 5–10 | the 8 PDF pages must be read for guidance; A writes all of it, B checks GPT's quotes against the PDFs, C has the sources attached |
| 3–4 Invite, form | 10–15 | 8–12 | 3–5 | two short texts; 5 answers to group |
| 5 Commit | 15–20 | 10–15 | 5–10 | the same notes; C still removes the extra rows of OPEN_ITEMS #75 |
| 6 Fulfill | 10–15 | 10–15 | 3–5 | three events; A and B keep reminders by hand |
| 7 Review | 15–25 | 10–15 | 5–10 | statuses, two answers, a summary and a decision |
| **Total** | **90–135 (1.5–2.25 h)** | **63–97 (1–1.5 h)** | **24–45** | |
| Briefing per method | 10 | 10 | 10 | reading the instruction (not counted) |

The model's own time in C01 was measured: 29.3 s for C and 12.9 s for B over all calls
(`results/benchmark_2026-11-14_summary.md`). It is included in the minutes above.

**The whole pilot:** about 3.5–5 hours with one person, briefings and breaks included. It can be split over two days
(C and B on one day, A on the other).

## Timing sheet (one row per step and method)

| Method | Step | Start | End | Minutes | Corrections (number) | Correction minutes | Stuck at | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | 1 Learn | | | | | | | |
| | 2 Meet | | | | | | | |
| | 3–4 Invite, form | | | | | | | |
| | 5 Commit | | | | | | | |
| | 6 Fulfill | | | | | | | |
| | 7 Review | | | | | | | |

After the session, put each method's deliverables (kit, form summary, action plan, review summary) on the blind
sheet (`scripts/benchmark_scores.py`) and score the completed tasks against `packages/C01.md` ⑦. Report the measured
minutes in the 2.8 table (C01 / B-S31).
