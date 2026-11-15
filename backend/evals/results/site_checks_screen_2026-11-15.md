# F-43 to F-47 on the screen, 2026-11-15

The checklist `evals/site_checks_checklist.md`, done on the running site (localhost:3000, demo database reset first)
by Claude Code in the browser, on Jessie's instruction. 0.3 asks for "anyone who did not build these features"; this run
is recorded as the tester's own. Real model (gpt-5.4, gw-sb-07) for the goal, kit, notes and chat. For F-44 run B and
F-45, the cycle was brought to step 6 through the site's API (goal, kit, notes, one commitment owned by Jordan Lee),
then checked on screen.

| Test | Check | Result | What the screen showed |
| --- | --- | --- | --- |
| F-43 | Empty reason is blocked | pass | "First, write why you are closing this cycle."; nothing closed |
| F-43 | Closed cycle in Decision history with the reason | pass | "Closed 2026-11-15 · Team reorganised" |
| F-43 | "Cycles in this app" up by 1 | pass | 0 → 1 |
| F-43 | New cycle at step 1 with the same goal | pass | cycle 2, step 1, Customer experience score |
| F-44 A | Delete after the goal: allowed, not in history, count unchanged, no goal | pass | history still 1 closed cycle; step 1 asks for a goal |
| F-44 B | Delete with a confirmed meeting: allowed, not in history, no goal | pass | the same |
| F-44 B | The chat no longer knows the commitment | pass | "How many of our commitments are done?" → "I couldn't find any done commitments…"; no mention of "Hold a weekly check-in" |
| F-45 | Step 6 and In progress unchanged after refresh, four pages and a team switch | pass | step 6, "Hold a weekly check-in", Jordan Lee, In progress |
| F-45 | Customer Success shows only its own cycle and an empty chat | pass | its step 6 is a preview with example content; the chat drawer is empty |
| F-46 | Hidden-results message, no cards, no AI explanation | pass, with #84 | "Results are hidden because this team has fewer than 4 members." The header above says "2026 survey, 3 of 5 responded" |
| F-46 | Chat gives no 2026 result | pass, with #80 | "In 2025, Q02 … scored 4.43 … up 0.18 … 89th percentile … 7 answers" (all match agent.db); no Synthetic Benchmark label |
| F-47 | Favorite (Q02, Q07, Q12, Q04) saved for Support Center - Evening | pass | "Saved favorite for this team" |
| F-47 | Customer Success shows its Default view | pass | its five decline items, not the other team's Favorite |
| F-47 | Reset to Default removes the Favorite | pass | Default view (Q02, Q07), "Save as favorite" again |
| B-S04 | No Decline tag for 2024 (no earlier survey) | pass | Score record → Every year: 2024 values with no tag; Survey overview offers only "2025 with 2024" and "2026 with 2025" |

**15 of 15 checks pass.** Two pass with a known problem: #84 (the message gives the wrong reason) and #80 (a
percentile without "Synthetic Benchmark").

Seen on the way, not part of a check:
- After a close and a new cycle, Decision history says "1 closed, 0 current" although cycle 2 exists at step 1.
- After the delete, the chat suggested checking "the commitments list on the team's notes or review summary page",
  a page that does not exist.
