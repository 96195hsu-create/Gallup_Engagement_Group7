# SPEC v1.5 — index

The team's build spec, **version 1.5 (2026-10-19)**, cut into one file per section. Each file is the team's v1.5 text
verbatim (the v1.3 plain-English rewording was replaced by the new version). Section numbers are unchanged, so
"SPEC 5.2" anywhere in the repo means section 5.2 below. Together the files are the only normative spec, except where
`spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides it for the running web app (stack, demo team, percentile
curves, MIN_N = 4, model API, four agents, steps 3–4 and several cycles in Demo 1, notifications in-app only).

Version 1.5 in one line: seven steps in four phases, several active cycles per team, reminders, invitation and
pre-meeting form, annual surveys and four annual KPIs, MIN_N 4, and no Interface Agent (screen requests in chat get
`SCREEN_REQUEST_UNSUPPORTED`).
## By section

| file | sections | open it to change |
| --- | --- | --- |
| `00_overview.md` | 0 How to read this spec, 0.1 Glossary, 1 What the product does | words we use, what the product is |
| `02_constants.md` | 2.1 Q12 items, 2.2 Business KPIs, 2.3 Time, 2.4 Settings, 2.5 Display formats | Q12 items, KPIs, the demo date, thresholds, how numbers are shown |
| `03_data.md` | 3.1 Tables, 3.2 Drafts and records, 3.3 Decision History | what is stored; when a draft becomes a record |
| `04_numbers.md` | 4 Computation rules (items 4.1–4.14) | how means, changes, percentiles, rankings, plan checks and evidence are computed |
| `05_workflow.md` | 5.1 Steps and screens, 5.2 Actions that change data, 5.3 Rules | the steps, the buttons, what is allowed when |
| `06_screens_and_chat.md` | 6.1 Chat flow, 6.2 Shell, cycle switcher and team switcher, 6.4 Survey overview views, 6.5 Other screens | what each screen shows; how a chat message is handled |
| `06_messages.md` | 6.3 Fixed messages | the exact wording of every fixed reply, notice and error |
| `07_agents_and_tools.md` | 7 Agents (7.1–7.4: four agents), 8 Tools | what each AI agent does; what it may look up |
| `09_guards.md` | 9.1 Input guard, 9.2 Output guard, 9.3 Numbers and placeholders | what is blocked; how AI text is checked |
| `10_model_and_rag.md` | 10 LLM client, 11 Retrieval (RAG) | the model connection; the Gallup documents the AI may quote |
| `12_build_and_tests.md` | 12 Repository layout, 13 Acceptance tests, 14 Open items and defaults | layout (see AGENTS.md for the current one), the tests that must pass, TBD defaults |

## By feature

The app's 7 display steps map to SPEC steps 0–5 (`05_workflow.md`, 5.1): display step 1 = SPEC steps 0–1, step 2 =
SPEC step 2, step 5 = SPEC step 3, step 7 = SPEC steps 4–5. Display steps 3, 4 and 6 are display-only.

| feature | sections |
| --- | --- |
| Results screen: goal, overall, three cards, full table | 2.1, 2.2, 2.5, 4.1–4.10 (4.10 = ranking), 5.2 (Set goal), 6.4, 6.3, 7.2 |
| Conversation kit | 5.2, 6.5 (screen 2), 7.3, 11 |
| After the meeting: notes, commitments, plan check | 3.2, 4.11, 5.2, 6.5 (screen 3), 7.4 |
| Review and what next | 4.12–4.13 (evidence), 5.2, 5.3, 6.5 (screen 4), 7.4 |
| Decision history | 3.3, 6.5 |
| Ask the assistant (chat) | 6.1, 7.1, 7.2, 7.3, 7.5, 9 |
| Fewer than 4 responses (privacy) | 2.4 (MIN_N), 3.1, 6.3 (`RESULTS_HIDDEN`) |
| What the AI may and may not write | 8, 9, 10 |
