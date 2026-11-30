> SPEC v1.7 (2026-10-22), section 5 Workflow (5.1–5.3). Verbatim team text; do not reword.

## 5. Workflow

### 5.1 Steps and screens

| step | phase | name | route |
| --- | --- | --- | --- |
| 1 | Learn | Read the results | `/results` |
| 2 | Meet | Plan the meeting | `/kit` |
| 3 | Meet | Invite the team (Demo 1) | — |
| 4 | Meet | Gather input (Demo 1) | — |
| 5 | Commit | Record what was agreed | `/meeting` |
| 6 | Fulfill | Track actions | `/track` |
| 7 | Fulfill | Review and decide | `/review` |

Other pages: Dashboard `/`, Survey overview `/overview`, Score record `/scores`, Decision History `/history`. If the existing app uses other route names, keep them and record the mapping in `docs/CODEMAP.md`.

- `cycles.step` is stored per cycle in the database. The current page and the selected cycle are UI state.
- **Changing pages, refreshing, switching teams, chatting or running an agent never changes a step.**
- Models are called only after a button click or a chat send. They are never called on page load, route change or dropdown change.

### 5.2 Actions that change data

Defaults prepared by code (user request 2026-11-16; they never write a record or change a step): Step 1 pre-selects
the available KPI that got relatively worse the most from the year before the baseline year (if none, the first
available one), with `GOAL_SUGGESTED` or `GOAL_SUGGESTED_FIRST`; the goal still never affects the ranking. Step 6 says
`TRACK_ON_TRACK` when nothing is past its due date, otherwise `TRACK_OVERDUE` with Mark done and Two more weeks on each
late commitment. After a confirmed review, the filled button is the suggested next step: every commitment done → Finish
this cycle; any not started → Change the plan; otherwise Keep going (`NEXT_SUGGESTED_*`). Next to the plan check, step 5 says how many
commitments are due by the first review (`PLAN_DUE_BY_REVIEW`); a later one is not a warning, since a commitment may run
over several check-ins.

Only these actions change data, and each only at its **allowed steps** of the active cycle. Only the "step change" column moves `cycles.step`. Demo 1 actions are in section 15.

| action | where | allowed steps | requires (first unmet → string in 6.4) | does | step change |
| --- | --- | --- | --- | --- | --- |
| Set goal | Step 1 | 1 | no current goal in this cycle; an available metric selected | Write goal (baseline = latest year available on `today()`). If MIN_N passes on the current survey: use the team's ranking on it (write it if missing), and set `cycles.ranking_id` and `linked_items_json`; then run Results Analysis `card_rationales` → cards draft (generated once and reused). If MIN_N fails: no ranking, no model call. | none |
| Change goal | Step 1; Step 7 option | 1 to 7 | goal set; an available metric selected; it differs from the current goal | Ask `SAME_DISCUSSION_QUESTION`. **Yes**: new goal row in this cycle and `replaced_on` on the old one; mark cards, kit and review_draft `needs_review`. **No**: write `decision` (change_goal) if a review is confirmed in this round; close the cycle (reason "goal changed"); open commitments become carry-overs; start a new cycle at step 1 with the new goal (as Set goal). | Yes: none. No: new cycle at 1 |
| Carry-over choice | Step 1 "Still open from Cycle n" | 1 | a choice; a reason for `close_with_reason` | Write `carryovers`. `bring` adds the commitment to the kit's "Last time on {item}" and to the meeting draft. Nothing changes before the manager chooses. | none |
| Use new survey | Step 1 | 1 | goal set; the cycle has no ranking or its ranking survey is older than the current survey; the current survey passes MIN_N; no meeting record yet | Use (or write) the team's ranking on the current survey; set `ranking_id` and `linked_items_json`; run `card_rationales`. | none |
| Create the kit | Step 2 | 1 to 7 | goal set; ranking exists; 1 or 2 opportunities ticked (the strength by default; `include_strength` false leaves it out, OPEN_ITEMS #67); a meeting length | Coach `generate_kit` → kit draft. | 1 → 2 |
| Regenerate part (`regenerate_kit_part`) | Step 2 | 2 to 7, while the kit can be changed | a kit; a part it has (agenda, questions, For you before, follow-ups, guidance) and, optionally, the positions of the chosen items | Coach `generate_kit` for the same topics and length (one model call); code keeps the rest of the kit and takes only that part, or a different item for each chosen one (a question for the same item first; an agenda item keeps its minutes). Nothing changes without the model or when nothing different comes back (`KIT_PART_UNCHANGED`). OPEN_ITEMS #68 | none |
| Write the explanations again (`redo_cards`) | Step 1 | 1 to 7, with a ranking | none | Results Analysis `card_rationales` again → a new `cards` draft. Shown when the explanations fell back; the notice says why (`RATE_LIMITED` or `MODEL_UNAVAILABLE`). OPEN_ITEMS #71 | none |
| Save kit edits | Step 2 | 2 to 7 | a kit draft exists | Input guard; new kit draft (`manager_edit`). | none |
| Save the meeting's question list (`save_question_list`) | Step 2 "Choose and order the questions"; step 5 "Questions for the meeting" | 2 to 5, until the meeting record is confirmed | a kit | One list of the team's chosen form questions, last time's follow-ups and the kit's questions to explore (only these; none invented), ticked and ordered by the manager, each optionally marked asked with a short note (names replaced). A new `meeting_questions` draft per save. By default every team question and follow-up and the kit's first three are ticked. Meeting mode shows the ticked ones in order; Confirm meeting record keeps the ticked ones and whether each was asked; Decision History shows them. No model. Added 2026-11-16. | none |
| Edit team member list | Step 5 "Edit team list" | any | a non-empty name | Add, rename or deactivate a member in `team_members`. Never deletes a member who owns a commitment. | none |
| Organize notes | Step 5 | 1 to 5 | ranking exists; notes not empty | Replace names (7.4) → Plan `extract_notes` → meeting_draft; `check_plan`. | 1 to 4 → 5 |
| Save draft | Step 5 | 5 | a meeting draft exists | Input guard on edited fields (not on the notes); new meeting_draft (`manager_edit`); `check_plan`. | none |
| Find action ideas from Gallup | Step 5 | 5 | one to three focus items of this cycle | Retrieve passages per focus item; Plan `action_ideas` → action_ideas draft (options in each Action field; the same focus items reuse it). Added 2026-11-16. | none |
| Fill in myself (no AI) | Step 5 | 4–5 | a ranking; a kit draft | New meeting_draft (`manager_edit`) with the notes (names replaced) and no commitments; nothing is sent to a model. Added 2026-11-16 (judges). | to 5 |
| (fill in myself, prefilled) | Step 5 | 4–5 | as Fill in myself | When the plan has no rows yet, it starts prefilled by code: focus items = the opportunities ticked for the meeting, one row per focus item, its action = the first saved Gallup idea for that item (or empty), due a week before the review. Still a draft; Confirm writes it. Added 2026-11-16 (user request: low-effort defaults). | as Fill in myself |
| Open the team check | Step 7 | 7 | open commitments | A team check for this review round: an anonymous link where each member marks every commitment and answers "Did we do what we said?" and "Did it make a difference?" (Yes / Partially / No); counts shown from FORM_MIN_N answers; step 7 preselects the team's majority answer for the manager to confirm or change. Added 2026-11-16 (judges); the two questions 2026-11-23. | none |
| Add 5 sample answers (demo) | Step 7 | 7 | the team check is open | Five demo answers. | none |
| Confirm meeting record | Step 5 | 5 | ≥ 1 commitment; 1 to 3 focus items from this cycle's items; every commitment linked to a focus item; no AI suggestion left unaccepted; first review date set (default meeting date + 30 days) | See below the table. | 5 → 6 |
| Update progress | Step 6 | 6, 7 | a non-retired commitment | Set `progress`; `schedule_reminders`. | none |
| Two more weeks (`postpone_due`) | Step 6, on a commitment past its due date | 6 | a non-retired commitment of this cycle | Retire the row and add a copy due 14 days after the later of today and its due date, keeping record, progress and status; `schedule_reminders`. Added 2026-11-16. Optional `due_date` sets that date instead (the screen's Undo, 2026-11-23). | none |
| Reminder settings | Step 6 | 6, 7 | none | Set `owner_reminders_on` / `monday_summary_on` for the cycle; `schedule_reminders`. | none |
| Open the review | Step 6 | 6 | a confirmed meeting record | Prefill the review draft's statuses from `progress` ("Tracked"). | 6 → 7 |
| Save draft | Step 7 | 7 | none | Input guard on answers; new review_draft with held date (default `today()`), team-confirmed statuses and answers. | none |
| Draft review summary | Step 7 | 7 | none | Save draft; compute evidence; Plan `review_summary` → review_draft. | none |
| Undo: previous version (`restore_draft`) | Step 2 kit, step 5 notes draft, step 7 review draft, after a redo | kit 2 to 7; meeting draft 5; review draft 7 | an earlier version of that draft | The version before the latest becomes the newest version again (a new row; nothing is deleted). Added 2026-11-16. | none |
| Confirm review | Step 7 | 7 | both answers non-empty; every non-retired commitment has a team-confirmed status | Write the `review` record (frozen values including evidence); set each commitment's `status`; regenerate `agent.db`. Then show the step 7 options. | none |
| Keep going | Step 7 | 7 | a review confirmed in this round | Write `decision`; `next_review_date` = held date + REVIEW_DEFAULT_DAYS; `review_round` += 1; `schedule_reminders`. | 7 → 6 |
| Finish this cycle (`new_focus`; was "New focus") | Step 7 | 7 | a review confirmed in this round | Write `decision`; close the cycle (reason "new focus"); open commitments become carry-overs; start a new cycle at step 1 with a new goal row for the same metric (baseline as of `today()`). It uses (or writes) the team's ranking on the current survey and sets the new cycle's `ranking_id` when MIN_N passes. | new cycle at 1 |
| Close this cycle | Home, sidebar | 1 to 7, before a review is confirmed | a reason | SPEC 15.1 built early (team decision 2026-11-01). As Finish this cycle, without a `decision`: `cycle_close` with the reason, close the cycle, carry-overs, new cycle at step 1 with the same goal. Carry-overs still waiting in the closed cycle wait in the new one. | new cycle at 1 |
| Delete this cycle | Home, sidebar | 1 to 7 | none | Set `deleted_on` and close the cycle: it leaves every screen, chat and `agent.db`, and its rows stay (records are never deleted). Commitments it brought in return to their cycle and wait in the new one. | new cycle at 1, no goal |
| Favorite view: Save / Reset | Survey overview | any | the manager clicks Save or Reset in `CONFIRM_SAVE_FAVORITE` / `CONFIRM_RESET_FAVORITE` | Write or delete the team's `team_view_prefs` row. | none |

What "Confirm meeting record" does:
1. Writes the `meeting` and `plan_check` records and `commitments`.
   - New rows start with progress and status `not_started`.
   - Brought carry-over rows keep their `commitment_id`, `progress` and `status`, and get this cycle's `cycle_id` and the new `record_id`. Each carry-over's item is added to the focus items, within the 3-item limit.
2. Sets `focus_item_ids_json`.
3. Sets `next_review_date` = first review date.
4. Runs `schedule_reminders`.
5. Regenerates `agent.db`.

Choosing items, charts or the Compare pair on Survey overview and Score record are view changes. They are code only and write no data, except on Save / Reset.

### 5.3 Rules

0. **First cycle.** When the session team has no active cycle, code creates one at step 1 with no goal and no ranking. This happens on the first visit, or after every cycle has been closed. Every cycle close (Change goal No, New focus) writes a `cycle_close` record with reason "goal changed" or "new focus".
1. **Order of checks** for any action. Nothing is written in any of these cases.
   1. Step after the allowed steps → `NOT_NOW`.
   2. Step before the allowed steps → `MISSING_PREREQ` with the step map below.
   3. First unmet requirement → `MISSING_PREREQ` with its string.

   Step map:
   - step 1 without a goal → "set a Business Goal";
   - steps 1 to 4 → "organize the meeting notes";
   - step 5 → "confirm the meeting record";
   - step 6 → "open the review";
   - step 7 before a confirmed review → "confirm the review".

   When the action's own first unmet requirement belongs to an earlier step, its requirement string is used instead. For example, Save kit edits at step 1 → "create the conversation kit".
2. Buttons are never greyed out, with one exception: KPIs the team has no data for are greyed in the goal selector. There are no error dialogs. Every page opens at any step; an empty page shows its empty-state text. Each page has one primary button.
   > **Changed 2026-10-30 (`spec/tasks/07_STRICT_FLOW.md`):** a step not reached yet is a preview, a finished step is read-only with Edit, and the allowed steps in 5.2 are tightened as that file lists.
3. Nothing is deleted. Drafts are versioned; records are replaced only through a new version.
4. **No model output changes a step, writes a draft or record by itself, or changes a preference.** Agents return JSON or tool calls; code validates them and performs the action. Chat never moves a step or writes a record.
5. "Ranking exists" means `cycles.ranking_id` is set.
   - If MIN_N fails, Set goal still writes the goal but no ranking. Every "ranking exists" requirement then uses "results are hidden because fewer than 4 people answered this survey".
   - When a newer survey that passes MIN_N becomes current, step 1 offers Use new survey.
6. Cards always render from the ranking. Their text is the current cards draft (labelled "AI draft") or `CARD_FALLBACK`.
7. **Carry-overs.** A carried-over commitment moves to the new cycle at Confirm meeting record and keeps its id. (Reconciliation after Adjust the plan: section 15.)
8. **Statuses.** `progress` (step 6) is the manager's tracking. The team-confirmed `status` (step 7) is the official record. Both use Not started / In progress / Done. Neither is ever turned into a score.
9. **Open commitment** = non-retired, and its current state ≠ `done`.
   - The current state is `status` if a review has been confirmed for it, otherwise `progress`.
   - Used for carry-overs, reminders, `MONDAY_SUMMARY` ({done} = commitments whose current state is `done`; {count} = non-retired commitments) and the step 6 progress text.
10. **Focus items.** They are chosen in step 5 from this cycle's items (whether a strength or an item outside the three may be chosen is [TBC]; until decided, only this cycle's three items).
    - At most MAX_FOCUS_ITEMS. The UI recommends one.
    - In Demo 1 the same item MUST NOT be a focus item of two active cycles.
