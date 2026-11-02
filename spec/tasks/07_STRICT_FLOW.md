# Task: strict flow, previews and Edit

Decided by the user on 2026-10-30 (`spec/OPEN_ITEMS.md` #60, #61). It replaces SPEC 5.3.2 "Every page opens at any step"
and tightens the allowed steps in SPEC 5.2; AGENTS.md rules 5 and 18 were updated to match.

## What changes (what a manager will see or get)

- **Not reached yet:** the step is a preview. It says what the step is for and shows example content. Nothing on it can
  be used, and one button leads to the work that opens it.
- **The current step** can be changed.
- **Finished:** the step is read-only, with an Edit button where a change is possible.
- **After Edit:** the steps after it lock again until it is confirmed again. What came after is kept and updated, never
  left showing old content.

| stage | meaning | the step it opens |
| --- | --- | --- |
| 0 | no goal | 1 |
| 1 | goal set | 2 |
| 2 | kit created | 3, 4 (optional), 5 |
| 3 | notes organized | (step 2 becomes read-only) |
| 4 | meeting record confirmed | 6 (steps 3, 4, 5 become read-only) |
| 5 | review opened | 7 (step 6 becomes read-only) |
| 6 | review confirmed | What next (step 7 becomes read-only) |

`cycles.step` keeps Demo 0 numbering (#46). `cycles.review_opened` tells tracking from the open review, and
`state_machine.stage()` turns both into this one scale, which the back end and `frontend/lib/flow.ts` share.

| Edit on | what happens | what follows from it |
| --- | --- | --- |
| Step 1, Change goal | SPEC 5.2 as before. Yes keeps the stage | New cards at once; the kit and an open review are marked. A confirmed review keeps the evidence it was confirmed with |
| Step 2, Edit the kit | Changed in place; the stage does not move | Nothing depends on the kit after the meeting. The team's questions stay in the new kit. If the length or topics no longer match a sent invitation or the form's votes, those steps say so |
| Step 5, Edit the meeting record | Back to stage 3 with the record as a draft. Steps 6 and 7 lock. Cancel returns, because only drafts changed | Confirm writes a new version (`replaced_by` on the old one) and reconciles commitments as SPEC 15.3: unchanged rows stay, a changed row becomes a new row that inherits `progress` and `status`, a removed row is retired, a new row starts `not_started`. Reminders and `agent.db` regenerate. Back to stage 4, so the review is opened and confirmed again |
| Step 6, Edit the statuses | Back to stage 4. Step 7 locks. Changes apply at once, so there is no Cancel | Open the review takes the statuses from step 6 and keeps the answers and the summary. A summary written before the statuses changed is marked |
| Step 7, Edit the review | Back to stage 5. What next locks. Cancel returns | Confirm writes a new version of that round's review and updates each commitment's `status` |

While a meeting record is being edited, steps 3 and 4, Organize notes and the carry-over choice stay closed. A later
round after Keep going does not replace an earlier round's review. After a cycle closes, nothing in it can be edited.

A confirmed meeting record shows the same two parts as before (notes, commitments), read-only, with the confirmed
commitments, owners, due dates and focus items (user request 2026-11-02).

## Ending a cycle (added 2026-11-01, OPEN_ITEMS #64)

The strict flow left the manager with no visible way out of a confirmed review or a half-done cycle. A cycle can now end
at any point:

| where | button | what it does |
| --- | --- | --- |
| Step 7, once the review is confirmed: sticky bar and What next | **Finish this cycle** (`new_focus`) | Closes the cycle; the next one starts at step 1 with the same goal |
| Home and the sidebar, stages 1 to 5 | **Close this cycle** (`close_cycle`, needs a reason) | The same, without a `decision`. SPEC 15.1 built early |
| Home and the sidebar, stages 1 to 6 | **Delete this cycle** (`delete_cycle`) | Sets `cycles.deleted_on`. The cycle leaves every screen, chat and `agent.db`; rows stay (AGENTS rule 6). The next cycle starts with no goal |

After a confirmed review the sidebar shows every step as done, and Home says the cycle is ready to finish. Closing or
deleting a cycle never loses a commitment: carry-overs that were still waiting move to the next cycle, and commitments a
deleted cycle brought in return to the cycle they came from. `core/db.py` adds new columns to an older `app.db`, so
pulling this change does not reset a team's demo.

Actions added to SPEC 5.2: `edit_meeting`, `edit_tracking`, `edit_review`, `cancel_edit`. Actions tightened:
`organize_notes` needs a kit; `update_progress` and `reminder_settings` stop when the review opens; `save_review_draft`,
`draft_review_summary` and `confirm_review` need the review open.

## Documents I changed

- `AGENTS.md` rules 5 and 18; `spec/SPEC/06_messages.md` (new messages); `spec/SPEC/05_workflow.md`,
  `spec/SPEC/03_data.md` (pointers to this file); `spec/OPEN_ITEMS.md`.

## For the coding agent

- Tests that prove it: `backend/tests/test_strict_flow.py`.
- Done when the tests pass, "Check before release" is green and the walk-through in `docs/log/PROGRESS.md` is repeated.
- The Demo 1 "Edit confirmed record" in Decision History (SPEC 15.3) stays not built: Edit lives on the step itself.
