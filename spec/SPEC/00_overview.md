> SPEC v1.7 (2026-10-22), section title, changes from 1.6, 0 How to read this spec, 0.1 Glossary, 0.2 Demo 0 scope, 1 What the product does. Verbatim team text; do not reword.

# State of the Team Agent: Build Specification

Version 1.7 (2026-10-22). Owner: Group 7. Aligned with the team handbook "State of the Team Agent: Product Narrative and IAF Framework" (Chinese tab, revision of 2026-10-22), the running web app (`localhost:3000`) and the course dataset v3.4. The chat assistant is specified in detail in `docs/tasks/04_CHAT_ASSISTANT.md`; this file contains the same rules.

**Changes from 1.6:**
- The minimum-size rule uses **team size**, not respondents. Result text no longer says the threshold comes from Gallup (source to be confirmed).
- **Eight** business KPIs (four new ones still to be added to the dataset). Metrics a team has no data for are greyed out in the goal selector.
- The chat is now a **free conversation**. The Orchestrator answers with 8 data tools, a sandboxed Text-to-SQL tool and Gallup retrieval, and hands off to other agents. It replaces `classify` and the modes `explain_card` and `gallup_qa`.
- There are two databases: `app.db` for computation and a read-only `agent.db` for agent tools.
- Fixed chat messages are limited to five cases. `SCREEN_REQUEST_UNSUPPORTED`, `WHY_REDIRECT`, `OUT_OF_SCOPE`, `CLARIFY_*` and `NOT_IN_DOCS` are gone.
- Names come from a team member list and are replaced before any text goes to a model. Owners are picked from that list and used only for reminders.
- Focus items: 0–3 per cycle, chosen in the meeting. Commitments link to a focus item.
- Missing owners or due dates only produce a plan-check warning; they no longer block confirmation.
- Notes extraction may add marked "AI suggestion" items.
- Meeting length can now be 60 minutes. Chat history is 4 turns. Labels "AI draft" and "AI-generated".
- Wording changes: "Next value: {year} survey", "Favorite", "Assessment at the time", "This cycle's items".
- Usage limits.
- Demo 1 details from the old 1.5 file are folded into section 15, and that file is deleted.

## 0. How to read this spec

- This file is the **only normative build spec**. The handbook explains *why*. If they disagree, report it in `docs/OPEN_ITEMS.md` and follow this spec until the team decides. If the dataset disagrees with this spec, **the dataset wins** (item text, teams, surveys, KPIs), with one exception: MIN_N stays 4. Record every such difference in `docs/OPEN_ITEMS.md`.
- **MUST / MUST NOT** are hard requirements. **SHOULD** is a strong default.
- Items marked **TBD** or **[TBC]** are not decided. Do **not** invent a value. Use the stated **default**, keep it as a named constant in the back-end config with a `# TBD` comment, and list it in `docs/OPEN_ITEMS.md` and the PR description.
- If something you need is not in this spec:
  - Write the question in `docs/OPEN_ITEMS.md` and the PR description.
  - Choose the most conservative option (show less data, give the model less freedom) and continue.
  - Never invent requirements, Gallup content, numbers or names.
- The back end is **Python 3.11+**. Where behaviour depends on the language (rounding), Python's standard library is the reference.
- The front end only displays values the back end returns. It never computes a mean, change, percentile, rank, band or threshold.
- All user-facing text, prompts, data labels and code comments are in **English**.

### 0.1 Glossary

| term | meaning |
| --- | --- |
| Cycle | One improvement cycle of a team: goal, this cycle's items, kit, meeting, commitments, reviews. Table `cycles`. |
| Phase | Learn (step 1), Meet (steps 2 to 4), Commit (step 5), Fulfill (steps 6 and 7). |
| This cycle's items | The three ranked items (one strength, two opportunities) from the cycle's ranking. Shown as "This cycle's items". Column `linked_items_json`. |
| Focus items | The 0 to 3 items the team chooses in the meeting (recommended: 1). They are set at "Confirm meeting record" and shown only after it. Every commitment links to one of them. Column `focus_item_ids_json`. |
| Business Goal | One of the eight KPIs (2.2), chosen per cycle as context. It never affects ranking. |
| Carry-over | A commitment still open when its cycle closed, offered at the next cycle's step 1. |
| Conversation kit | Step 2 output, with six parts: an agenda; Questions to Explore; Manager Self-Reflection Questions; sourced Gallup guidance; "Last time on {item}"; questions from the team (Demo 1). |
| Decline Indicator | Flag on an item whose displayed change since the previous survey is ≤ −0.15. It never affects ranking. |
| Synthetic Benchmark | Our simulated percentiles (4.5). Always labelled with this name. |
| Decision History | All confirmed records of a team across cycles, plus the dataset's earlier decisions. It does not show owners of app commitments. |
| Draft / record | Model output and unconfirmed manager edits are drafts. What the manager confirms becomes a record (3.2). |
| Team member list | Names of the manager and the team members, kept by the manager in `app.db`. It is used only to replace names before text reaches a model, and to choose owners. |
| AI suggestion | Content the notes did not state but the model proposes (for example a due date). It is marked "AI suggestion" until the manager accepts or removes it. |

### 0.2 Demo 0 scope

Demo 0 is the smallest version that runs one cycle end to end. Features marked **Demo 1** are specified (section 15) so the design stays consistent, but MUST NOT be built yet:
- leave the module and raise `NotImplementedError`;
- never call it;
- show the UI element as "Soon".

| area | Demo 0 | Demo 1 |
| --- | --- | --- |
| Steps | 1, 2, 5, 6, 7 | 3 Invite the team, 4 Gather input. The sidebar shows them as "Soon"; they are not links. |
| Pages | Dashboard, Survey overview (Default and Favorite), Score record, Decision History | Metrics page, multi-cycle Dashboard |
| Cycles | One active cycle per team | Up to 3; cycle picker per commitment |
| Step 7 options | Finish this cycle, Keep going, Change goal | Adjust the plan |
| Other actions | Set goal, Change goal, carry-over choice, kit, notes, commitments, team member list, track, reminder previews, review | Start a new cycle, Close cycle, Reschedule review, Edit confirmed record, Regenerate |
| Chat | Full free conversation: Orchestrator with the 8 data tools (including `calculate` and `sql_sandbox`) and Gallup retrieval | Hand-offs to `adjust_kit` and the Action Assistant modes. In Demo 0 the assistant says these are not available yet and shows a "Go to" button. |
| Agent modes | Orchestrator `chat`; Results Analysis `card_rationales`; Coach `generate_kit`; Plan & Follow-up `extract_notes`, `review_summary` | Coach `adjust_kit`, `form_themes`; Plan & Follow-up `plan_check_text` (Demo 0 uses template text), `invite_message`, `assistant_unstick`, `assistant_prep_review`, `assistant_update` |
| Other | BM25 over d01 to d04 | Embeddings; response distribution view; any real email or calendar sending |

## 1. What the product does

A manager uses the app to turn one team's Gallup Q12 survey results into three things: a team conversation, a few owned commitments, and regular check-ins.

One cycle walks through seven steps in four phases (Learn, Meet, Commit, Fulfill). The app also has a Dashboard and three record pages (Survey overview, Score record, Decision History). An "Ask" button on every page opens the chat assistant.

Only the manager signs in. Team members never see individual results. They appear in three places only:
- in the team member list;
- as commitment owners;
- in Demo 1, through the anonymous pre-meeting form.

Code computes every number, runs the ranking, moves the workflow state, schedules reminders and writes all data. The language model does three things: understands requests, writes wording, and in chat chooses which tools to call (including SQL that runs only in a sandbox).

The model never sees a team id, other teams, individual answers or names from the team member list. It never does any of the following:
- explains *why* a score changed, or generates possible causes;
- decides actions for the team, or judges whether an action worked;
- moves a step or writes data.
