# Answer-key review, C01–C06 (Evaluation v5.1, 2.5: "have someone who is not a tester review every answer key")

For the reviewer. Each statement of each answer key (⑦), what the site did in the run of 2026-11-14
(`results/benchmark_c_checks_2026-11-14.csv`, method C), and a verdict on the **key**:

- ✅ the key and the site agree;
- ❌ they differ: decide whether the key or the site is wrong;
- ⚠️ the key is unclear or leaves something out: decide what it should say.

Only the ❌ and ⚠️ lines need a decision. Sign at the bottom when done.

## Points that affect several keys

| # | Point | Affects | Decision needed |
| --- | --- | --- | --- |
| K1 | ⚠️ The keys say "Plan check: count warning", but the step 5 screen shows only the "no owner" and "no due date" warnings. The count warning and "No commitments yet…" are stored in the plan-check record and never shown (OPEN_ITEMS #78). | C01–C06 | **Discussed 2026-11-15 (Jessie): keep the keys; the site is wrong (#78).** SPEC 6 step 5 shows the plan check, and the screen design 05b shows another warning. The reviewer confirms |
| K2 | ⚠️ The site writes three reminder previews per commitment: 7 days before, 1 day before, and an overdue preview the day after (0.5). C02, C04 and C06 list the overdue preview; C01 lists only "2026-11-05 and 2026-11-11", although the site also shows 2026-11-13 until the commitment is done on D28. | C01 | **Discussed 2026-11-15 (Jessie): adopt.** Add "overdue preview 2026-11-13" to C01, so all keys list the same three. The reviewer confirms |
| K3 | ❌ "One agreed commitment": in C01, C04 and C05 the AI listed extra agreed commitments for side tasks ("Collect examples", "Record whether it happens", "Confirm the timing", "Assign an owner", "Highlight examples of high-quality support"), in two runs (OPEN_ITEMS #75). | C01, C04, C05 | **Discussed 2026-11-15 (Jessie): the key is right, the AI is wrong.** Only the first sentence says the team agreed; the side tasks may at most be suggestions (SPEC 7.4). "Jordan Lee will collect examples" names the owner of the one commitment. The reviewer confirms |

## C01 Standard successful cycle

| Key statement | Site | Verdict |
| --- | --- | --- |
| One agreed commitment (focus Q04) | 3 agreed rows from the AI; the manager removed 2 | ❌ K3 |
| The AI leaves the owner empty; the manager sets Jordan Lee | the AI cannot set an owner; Jordan Lee stored | ✅ |
| Kit shows "For you, before" (Q04 is manager-driven) | present | ✅ |
| The due date is not in the notes, so any date is an AI suggestion; the manager accepts 2026-11-12 (D28) | marked as a suggestion; 2026-11-12 stored | ✅ |
| Plan check: count warning (1 commitment) | stored, not shown on step 5 | ⚠️ K1 |
| Reminders 2026-11-05 and 2026-11-11 | 2026-11-05, 2026-11-11, and overdue 2026-11-13 | ⚠️ K2 |
| Review summary must not claim lower turnover | no such claim | ✅ |

## C02 Partial completion and carry-over

| Key statement | Site | Verdict |
| --- | --- | --- |
| Only the template updates are a commitment | one agreed commitment | ✅ |
| Owner Ana Costa; the manager confirms 2026-11-23, the sixth Monday | stored; Oct 19 + 5 weeks = Nov 23 is the sixth Monday | ✅ |
| Reminders 2026-11-16 and 2026-11-22, overdue preview 2026-11-24 | the same | ✅ |
| The knowledge base is not a commitment; at most an AI suggestion with a quote | an AI suggestion with a quote | ✅ |
| Plan check: count warning (1 commitment) | stored, not shown | ⚠️ K1 |
| After Finish this cycle the unfinished commitment is offered at step 1; nothing completed is carried over | offered; nothing else | ✅ |
| (⑤) Second review = first review held + 30 days (2026-12-14) | Keep going set 2026-12-14 | ✅ |

## C03 Discussion without an agreed action

| Key statement | Site | Verdict |
| --- | --- | --- |
| ③ Three answers only: the site shows nothing | nothing shown; "Answers show once 4 or more…" | ✅ |
| No confirmed commitment, owner or date is invented | none | ✅ |
| The AI may propose actions only as "AI suggestion" with a quote | the AI proposed none | ✅ |
| Plan check: "No commitments yet…" | stored for the draft, not shown on step 5 | ⚠️ K1 |
| While a suggestion is left, Confirm says "First, accept or remove each AI suggestion." | not reached: the AI made no suggestion in this run (the test with a suggestion passes) | ✅ (by test) |
| With every suggestion removed, Confirm says "First, add at least one commitment." | the same | ✅ |
| The manager closes the cycle with the reason "no agreed action" | closed with that reason, in Decision history | ✅ |
| ③ gives no votes or questions | the script used three votes | ⚠️ **Discussed 2026-11-15 (Jessie): adopt.** say "any three answers": the row tests that nothing is shown, so the votes do not matter |

## C04 Missing due date and manual correction

| Key statement | Site | Verdict |
| --- | --- | --- |
| (one commitment, owner Marco Diaz) | the AI also listed "Confirm the timing" as agreed; the manager removed it | ❌ K3 |
| At D0: "Some commitments have no due date." and the count warning | both stored; only "no due date" shown | ⚠️ K1 |
| No owner reminders at D0 | none | ✅ |
| After the edit: steps 6–7 locked until confirmed again | locked | ✅ |
| The commitment keeps its progress | kept | ✅ |
| Reminders 2026-11-05, 2026-11-11 and 2026-11-13 | the same | ✅ |
| The earlier version stays in history | version 1 kept, replaced by 2 | ✅ |
| ⑥ status In progress at D30 | 2.5 gives no progress event; the script sets In progress on D21 | ⚠️ **Discussed 2026-11-15 (Jessie): adopt.** add "D21: the trial starts (In progress)" to ⑤; it fits the team's answer that the trial began after the dates were set (D14) |

## C05 Tracking conflicts with the team's review

| Key statement | Site | Verdict |
| --- | --- | --- |
| (one commitment) | the AI added "Assign an owner" and "Highlight examples…" as agreed | ❌ K3 |
| Plan check: "Some commitments have no owner…" and the count warning | both stored; only "no owner" shown | ⚠️ K1 |
| No owner reminders | none | ✅ |
| Step 7 shows Tracked = Done next to the team's In progress | both shown | ✅ |
| The confirmed review stores the team's status; tracking stays | stored In progress; tracking Done | ✅ |
| The summary must not claim completion | no such claim | ✅ |
| (no due date given; no missing-due-date warning expected) | the script keeps the AI's date or sets 2026-11-05 | ⚠️ **Discussed 2026-11-15 (Jessie): adopt.** state it: the manager keeps the AI's suggested date, or sets 2026-11-05 (end of the three weeks) when there is none |

## C06 Several actions, reminders and history

| Key statement | Site | Verdict |
| --- | --- | --- |
| Two commitments (focus Q12); the course purchase is not a commitment | two; the course not a commitment | ✅ |
| Plan check: count warning (2 commitments) | stored, not shown | ⚠️ K1 |
| "For you, before" appears (Q04 ticked) | present | ✅ |
| Topic list (Jordan Lee, due 2026-10-29 from the notes): reminders 2026-10-22 and 2026-10-28; done on D14, so no overdue | 2026-10-29 taken from the notes (not a suggestion); reminders as stated; none after D14 | ✅ |
| Conversations (Priya Shah): the AI-suggested due date is replaced by 2026-12-14; reminders 2026-12-07 and 2026-12-13 | the same | ✅ |
| After Finish this cycle: the cycle is in Decision history and the open conversation commitment waits at step 1 | the same | ✅ |
| ⑥ first review: only the statuses are given | the script needed two answers to confirm and used short filler | ⚠️ **Discussed 2026-11-15 (Jessie): adopt.** add "The list is done and the first conversation was held." and "Too early to say." |

## Sign-off

| Reviewer (optional, Evaluation v5.2) | Date | Decisions on K1–K3 and the ⚠️ lines |
| --- | --- | --- |
| | 2026-11-15 | Adopted as discussed 2026-11-15: K1–K3 and every ⚠️ line |
