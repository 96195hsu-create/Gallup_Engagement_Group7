# F-43 to F-47 on the site: checklist (Evaluation v5.1, Part 1, "Cycle, privacy and state")

For the person assigned in 0.3 ("anyone who did not build these features"). About 30 minutes. Every expected
result below was already checked through the API by `scripts/site_checks.py` (results in
`results/site_checks_<date>.csv`). Here you confirm that the **screen** shows the same. If you see anything else,
write it down: it is a failure.

**Before each test:** `cd backend && uv run python pipeline/build_app_db.py`, restart the back end, open
http://localhost:3000. Team Support Center - Evening unless stated. Record one row per test in
`results/run_log.csv` (testing_type `feature`, method `C-multi`).

## F-43 Close this cycle

1. Step 1: set the goal **Customer experience score**.
2. Sidebar → **Close or delete this cycle** → **Close this cycle**, leave the reason empty, confirm.
   - [ ] Blocked; nothing closes.
3. Same again with the reason `Team reorganised`.
   - [ ] **Decision history** shows the closed cycle with the reason "Team reorganised".
   - [ ] "Cycles in this app" went up by 1.
   - [ ] A new cycle is on step 1 with the goal Customer experience score.

## F-44 Delete this cycle (two runs)

Run A: set the goal, then sidebar → **Delete this cycle**, confirm.
Run B (reset first): set the goal, create a 30-minute kit with Q07, paste any notes, **Organize notes**, add one
commitment, **Confirm meeting record**, then **Delete this cycle**.

For each run:
- [ ] Allowed.
- [ ] The cycle is not in Decision history; the count did not go up.
- [ ] The new cycle has no goal (step 1 asks for one).
- [ ] Run B: the chat no longer knows the deleted cycle's commitment (ask "How many of our commitments are done?").

## F-45 Refresh, pages, other team

1. Reach step 6 with one commitment (Run B steps, without deleting); set it to **In progress**.
2. Refresh the browser; open Survey overview, Score record, Decision history, then step 6 again.
3. Switch the team to **Customer Success**, look at its steps and its chat; switch back.
   - [ ] Step 6 and the commitment with In progress are unchanged.
   - [ ] Customer Success shows only its own cycle (no commitment from Support Center - Evening) and an empty chat.

## F-46 Payroll is hidden

1. Switch the team to **Payroll**.
   - [ ] Step 1 says "Results are hidden because this team has fewer than 4 members." and shows no cards.
   - [ ] No AI explanation appears (no model call).
2. Chat: "How did Q02 do this year?"
   - [ ] The answer gives no 2026 result for Payroll; it may use earlier years.

Known issue to confirm, not to fix: the message says "fewer than 4 members", but Payroll has 7 people on its list
and is hidden because only 3 of 5 eligible responded (OPEN_ITEMS #84).

## F-47 Favorite view

1. Support Center - Evening → **Survey overview** → choose some items → **☆ Save as favorite** → **Save**.
2. Switch to **Customer Success** → Survey overview.
   - [ ] Customer Success shows the Default view, never the other team's Favorite.
3. Back to Support Center - Evening → **Reset to Default** → **Reset**.
   - [ ] The Favorite is gone; the Default view shows.
