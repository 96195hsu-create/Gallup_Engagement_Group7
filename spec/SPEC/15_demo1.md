> SPEC v1.7 (2026-10-22), section 15 Demo 1 (specified, not built). Verbatim team text; do not reword.

## 15. Later features (specified; may be built at any time)

### 15.1 Several cycles

- MAX_ACTIVE_CYCLES = 3. The UI recommends one at a time.
- Every action runs on the selected cycle. The sidebar's "This cycle" becomes a cycle switcher; switching changes no state.
- The Dashboard lists every active cycle with its next step.
- One meeting may cover several cycles. Each commitment then gets a cycle in step 5 (a cycle column, default the selected cycle).
- The same item MUST NOT be a focus item of two active cycles. On a clash: `ITEM_IN_ACTIVE_CYCLE` = "{item} is already a focus item of {cycle_name}. Add actions there, or close that cycle first."
- **Start a new cycle** (Dashboard, any step): requires active cycles < MAX_ACTIVE_CYCLES. Otherwise `CYCLE_LIMIT` = "This team already has {n} active cycles. Close one before starting another."
- **Close cycle** (Dashboard or Decision History): requires a reason. It writes `cycle_close`, and open commitments become carry-overs into the next cycle the manager opens, or into another active cycle the manager chooses. If that cycle is past step 1, the carry-overs show on the Dashboard and the cycle's current step.

### 15.2 Steps 3 and 4

**Step 3, Invite the team.**
- The manager chooses date, start time, length (20/30/45/60, the kit's lengths; it starts at the kit's length. Changed from 15/30/45/60 by the user's decision 2026-11-05, OPEN_ITEMS #70) and place.
- Code shows how many people are free (from free/busy only).
- Plan & Follow-up `invite_message` drafts `Invite {subject, body, citation_ids}`. It contains no survey numbers; only the meeting date, time and length may appear. Fallback: a template invitation.
- Send writes `invites(invite_id, cycle_id, meeting_date, start_time, length_min, location, message, sent_on, replies_json)`. In the prototype this is simulated.
- Replies: accepted / maybe / declined / no reply, with "Remind" for those who have not replied.
- Step change: 2 → 3.

**Step 4, Gather input.**
- An anonymous pre-meeting form: a vote on which item to start with, plus free questions. It is stored in `input_forms(form_id, cycle_id, opened_on, closes_at, response_count, votes_json, questions_json)`, with no identity, answer time or order.
- The form closes at the meeting start, with a reminder the day before.
- Below FORM_MIN_N responses, nothing is shown: `FORM_HIDDEN` = "Answers show once {n} or more people have responded. Answers are anonymous."
- At or above FORM_MIN_N:
  - questions are shown in random order, with no names or times;
  - Coach `form_themes` groups them into `FormThemes {themes: [FormTheme{title, question_indexes}], citation_ids}`, never guessing authors or causes (fallback: list the questions);
  - "Add to the meeting kit" puts the chosen questions under "Questions from the team", marked "From the team".
- Step change: 2 or 3 → 4.

### 15.3 Other Demo 1 actions and modes

- **Adjust the plan** (step 7 option):
  - writes `decision`; `review_round` += 1; step 7 → 2;
  - the next Organize notes carries the non-retired commitments over;
  - reconciliation:
    - unchanged rows keep their row;
    - a changed row (text, owner or due date) becomes a new row that inherits `progress` and `status`, and the old row is retired;
    - removed rows are retired;
    - new rows start `not_started`.
- **Reschedule review** (steps 6, 7): requires a date after `today()`; sets `next_review_date`.
- **Edit confirmed record** (Decision History, current `meeting` or `review` version):
  - writes a new version with `replaced_by` on the old one, and copies the frozen values;
  - a meeting edit reconciles commitments as above and writes a new `plan_check` version.
- **Regenerate** (each model-written box, at its own steps): re-runs the mode and makes a new draft version. It never touches records.
- **Coach `adjust_kit`** (chat hand-off): input is the current kit, the instruction and the chunks it cites. It outputs a new `Kit` draft, shown on step 2 as "AI draft". Fallback: keep the current kit.
- **Plan `plan_check_text`**:
  - input: `PlanCheck` and d04 chunks;
  - output: `PlanCheckText {message, suggestions, citation_ids}`, explaining only the flags code found;
  - fallback: the template texts.
- **Plan `assistant_unstick`, `assistant_prep_review`, `assistant_update`** (chat hand-off; needs ≥ 1 non-retired commitment):
  - input: chat history, commitments (no owner names), next review date;
  - output: `AssistantReply {text, options_for_team, citation_ids}`;
  - ideas are options to take back to the team, never a new commitment. Project-written ideas are labelled "Written by the app".
  - fallback: `MODEL_UNAVAILABLE`.
- **Metrics page**: shows `compute_product_kpis()`, labelled "Simulated demo data".
