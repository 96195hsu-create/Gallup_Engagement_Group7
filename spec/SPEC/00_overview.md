> SPEC v1.5 (2026-10-19), section 0, 1, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 0. How to read this spec

- This file is the **only normative source** for building the app. The team's framework and design docs (kept outside the repo) explain *why*. If they disagree with this spec, **this spec wins**. Do not implement anything that appears only in those docs.
- **MUST / MUST NOT** are hard requirements. **SHOULD** is a strong default.
- Items marked **TBD** are not decided. Do **not** invent a value. Use the stated **default** exactly, keep it in `config.py` as a named constant with a `# TBD` comment, and list it in the PR description.
- If something you need is not in this spec, stop and ask in the PR or issue. Do not guess.
- Reference implementation: **Python 3.11+**. Where behaviour depends on the language (rounding), Python's standard library is the reference.
- All user-facing text, prompts, data labels and code comments are in **English**.

### 0.1 Glossary

| term | meaning |
| --- | --- |
| Cycle | One improvement cycle of a team on one focus item: goal, ranking, kit, meeting, commitments, reviews. Table `cycles`. A team MAY have several active cycles (at most MAX_ACTIVE_CYCLES); the same item MUST NOT be the focus of two active cycles. |
| Phase | Learn (step 1), Meet (steps 2 to 4), Commit (step 5), Fulfill (steps 6 and 7). |
| Business Goal | One of the four dataset KPIs, chosen per cycle as context. It never affects ranking. |
| Carry-over | A commitment still open when its cycle closed. The next cycle's step 1 offers: bring it to this meeting, close it with a reason, decide later. |
| Conversation kit | Step 2 output: agenda, Manager Self-Reflection Questions, Questions to Explore, sourced Gallup guidance, "Last time on this item", questions from the team. |
| Pre-meeting form | Step 4: anonymous vote on where to start plus free-text questions. Stores no respondent identity; shows nothing below FORM_MIN_N responses. |
| Reminder | In-app reminder to an owner 7 days and 1 day before the due date and when overdue, plus a Monday summary to the manager. |
| Decline Indicator | Flag on an item whose displayed change since the previous survey is ≤ −0.15. It never affects ranking. |
| Synthetic Benchmark | Our simulated percentiles. Always labelled with this name. |
| Decision History | All confirmed records of a team across cycles. |
| Draft / record | Model output and unconfirmed manager edits are drafts. What the manager confirms becomes a record (3.2). |

## 1. What the product does

A manager uses the app to turn Gallup Q12 survey results for one team into a team conversation, a few owned commitments, and regular check-ins. One cycle walks through seven steps in four phases (Learn, Meet, Commit, Fulfill); the app also has a Dashboard and three record pages (Survey overview, Score record, Decision History). A team may run several cycles at once, each on a different item. Team members take part through the anonymous pre-meeting form, the meeting and the reviews; they never see individual results. Code computes every number, runs the ranking, moves the workflow state and writes all data; the language model only understands requests and writes wording. The model never sees raw statistics (9.3), never explains *why* a score changed, never generates possible causes, never decides actions for the team, never judges whether an action worked, never writes data, and never sees or infers anything about individual employees.
