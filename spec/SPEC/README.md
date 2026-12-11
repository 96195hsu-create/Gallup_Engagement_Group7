# SPEC v1.7 — index

The team's build spec, **version 1.7 (2026-10-22)**, cut into one file per section. Each file is the team's text
verbatim. Section numbers are unchanged, so "SPEC 6.4" anywhere in the repo means section 6.4 below. Together the
files are the only normative spec. Where a task file in `spec/tasks/` disagrees, the task file wins for that task.

Version 1.7 in short: MIN_N 4 on the **number of respondents** (decided 2026-11-16); **eight** business KPIs (unavailable ones grey in the goal selector);
the chat is a free conversation by the Orchestrator with 8 data tools, a Text-to-SQL sandbox and Gallup retrieval;
two databases (`app.db` for computation, read-only `agent.db` for agent tools); five fixed chat messages; names
replaced from a team member list before any text reaches a model; 0–3 focus items per cycle; missing owners or due
dates only warn; "AI suggestion" items in notes; 60-minute meetings; "Next value", "Favorite", "Assessment at the
time", "This cycle's items"; usage limits.

**Status, December 2026:** every feature is built, including all of section 15 (AGENTS.md rule 18).
Where a section still says "Demo 0", "Demo 1", "Soon" or "not available yet", read it as the order things were built in.
What differs from the text is in `docs/log/SPEC_CONFORMANCE.md`.

## By section

| file | sections | open it to change |
| --- | --- | --- |
| `00_overview.md` | changes from 1.6, 0 How to read this spec, 0.1 Glossary, 0.2 Scope, 1 What the product does | words we use, what was built first and what later |
| `02_constants.md` | 2.1 Q12 items, 2.2 Business KPIs, 2.3 Time, 2.4 Settings, 2.5 Display formats and labels | Q12 items, the eight KPIs, the demo date, thresholds, how numbers are shown |
| `03_data.md` | 3.1 Build and tables, 3.2 Drafts and records, 3.3 Decision History, 3.4 Agent database | what is stored; when a draft becomes a record; what agents may read |
| `04_numbers.md` | 4 Computation rules | how means, changes, percentiles, rankings, plan checks and evidence are computed |
| `05_workflow.md` | 5.1 Steps and screens, 5.2 Actions that change data, 5.3 Rules | the steps, the buttons, what is allowed when |
| `06_screens_and_chat.md` | 6.1 Chat ("Ask"), 6.2 Chat sources, 6.3 Shell, 6.5 Survey overview and Score record, 6.6 Other pages | what each page shows; how a chat message is handled |
| `06_messages.md` | 6.4 Text catalog | the exact wording of the five fixed chat messages and every interface text |
| `07_agents_and_tools.md` | 7 Agents (7.1–7.4), 8 Tools (8.1–8.3, incl. the Text-to-SQL sandbox) | what each AI agent does; what it may look up |
| `09_guards.md` | 9.1 Input guard, 9.2 Output guard, 9.3 Numbers and placeholders, 9.4 Output check (chat) | what is blocked; how AI text is checked |
| `10_model_and_rag.md` | 10 Model client and limits, 11 Retrieval (RAG) | the model connection, usage limits; the Gallup documents the AI may quote |
| `12_build_and_tests.md` | 12 Repository, 13 Acceptance tests, 14 Open items and defaults | the tests that must pass, TBD defaults |
| `15_demo1.md` | 15 Later features (all built) | several cycles, steps 3 and 4, other later actions |

## By feature

| feature | sections |
| --- | --- |
| Step 1: goal, three cards, ranking | 2.1, 2.2, 2.5, 4, 5.2, 6.4, 6.6, 7.2 |
| Step 2: conversation kit | 5.2, 6.6, 7.3, 11 |
| Step 5: notes, focus items, commitments, plan check | 3.1, 3.2, 4, 5.2, 6.6, 7.4 |
| Steps 6 and 7: tracking, reminders, review, what next | 3.1, 4, 5.2, 5.3, 6.6, 7.4 |
| Survey overview, Score record | 6.5 |
| Decision History | 3.3, 6.6 |
| Ask (chat) | 3.4, 6.1, 6.2, 7.1, 8.2, 8.3, 9.4, 10 |
| Minimum team size (privacy) | 2.4 (MIN_N), 3.4, 6.4 (`RESULTS_HIDDEN`) |
| What the AI may and may not write | 1, 8, 9, 10 |
