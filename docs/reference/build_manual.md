# Team Agent Demo Build Manual (summary)

Source: the team's build manual PDF (Group 7, 13 pages, received 2026-10-14). The PDF itself is not in the repo: it is
11.6 MB, and the manual warns that its screenshots contain the key. This is a text summary; for the screen designs on
pages 4–13, `docs/reference/ui_reference.md` wins. How the code follows it: `docs/log/SPEC_CONFORMANCE.md`; decisions
still open: `docs/log/OPEN_ITEMS.md`.

## 1. Purpose (p.1)

Turn the instructor's prompt ("build an engagement chatbot") into a build manual a coding agent can run on its own:
locked to the SPEC v1.3 architecture, cut down to the smallest cycle that runs, with GW Azure, privacy and responsible
AI written as testable rules. The full prompt is `docs/tasks/02_DEMO0_BUILD.md`.

- Priority: task prompt > SPEC.md > AGENTS.md > dataset documents.
- Demo 0 runs one cycle: Step 0 set the Business Goal (one of 4 KPIs) → Step 1 read the results and the 3 cards →
  Step 2 create the conversation kit (questions only, no causes) → Step 3 paste meeting notes, turn them into
  commitments, manager confirms → Step 4 record one review (two questions + three layers of evidence) → Step 5 next
  step (only Keep going / New focus).
- Build: raw → team-level app.db; means, changes, Synthetic Benchmark, Decline, ranking; the Step 0–5 state machine with
  drafts kept apart from records; screens 1–4, Decision History (read-only), chat; 6 modes of the Orchestrator,
  Results Analysis, Coach and Plan & Follow-up; input / output guards, the Azure client, a fallback without a key.
- Not yet: Interface Agent and Customizable Views; Action Assistant, adjust_kit; Change goal, Adjust the plan,
  Reschedule; Edit confirmed record, Regenerate; Metrics page, LLM cache, embeddings; response distribution charts,
  email / notifications.
- Phases P0–P8, each Plan (written into PROGRESS.md) → Build → full pytest → Fix; a test failing 3 times goes into
  OPEN_ITEMS.md; never weaken a test or change a SPEC 13 expected value. **P7 (connect Azure) is done by a person on
  their own computer; the agent never touches the key.**
- Bottom line: numbers, rankings, states and database writes are all done by code; the model only writes text, never
  sees raw statistics, never explains why a score changed, never guesses causes, never judges whether an action
  worked; everything the model writes is a draft until the manager presses Confirm.

## 2. Demo Profile: 9 things to decide before starting (p.2)

| # | topic | SPEC v1.3 | what is actually true | Demo 0 does this |
| --- | --- | --- | --- | --- |
| 01 | Q12 item text | Q05 "My manager…", Q09 "My coworkers…", Q00 "…company…" | Gallup's site and the dataset say "My supervisor…", "My associates or fellow employees…", and Q00 "…organization…" | `q12_items.csv` is the only source, locked by a test; SPEC 2.1 to be corrected |
| 02 | Minimum group size | MIN_N = 4 | dataset rule n ≥ 5; 8 team-years cannot be shown | MIN_N = 5, RESULTS_HIDDEN text changed to match |
| 03 | Business KPIs | 6, quarterly | 4, annual; safety removed in v3.2 | use the dataset's 4; "Next quarterly update" becomes "Next annual update" |
| 04 | Survey frequency | S1–S3, about every six months | annual census 2024, 2025, 2026; 2026 results released 9/30 | three annual surveys; DEMO_TODAY = 2026-10-14 |
| 05 | Percentiles | generate.py makes a curve per item | the dataset says percentiles are not modelled | Synthetic Benchmark from the cross-team distribution of team means, always labelled |
| 06 | Who the manager is | DEMO_MANAGER = Sarah | the dataset has manager_id only, no team for Sarah | "Demo Manager"; the switcher lists all 38 teams in demo mode |
| 07 | Azure deployment name and API version | read from environment variables; version default 2024-10-21 | the Teams post gives only the resource, endpoint and key | copy them from basic_config_connect.ipynb into .env; the agent never guesses, and falls back when missing |
| 08 | Key environment variable | AZURE_OPENAI_API_KEY | the instructor uses GW_AZURE_OPENAI_KEY | read the instructor's name first, SPEC's name as a fallback |
| 09 | Gallup documents and RAG | four PDFs d01–d04; Gallup web pages pending permission | the PDFs are not in the zip; Q12 text is Gallup proprietary | PDFs in `rag/sources/` (git-ignored), no crawling of Gallup's site; the repo must be private |

Data reminder: the dataset is answer-level, so `build_app_db.py` first totals it into c1–c5 counts; raw rows, age and
tenure never enter app.db. `Dataset/dev/` is never shown to the agent, and is best left out of the repo entirely.

## 3. Handover: running within 30 minutes (p.3)

1. Create a **private** repo (Q12 is Gallup proprietary content, and the data has answer-level rows). Put AGENTS.md at
   the root; add SPEC and the task prompt.
2. Add the data without committing it: unzip `Dataset_v3.4.zip` into `Dataset/` and delete `Dataset/dev/`; put the four
   Gallup PDFs in `rag/sources/`; put the instructor's `basic_config_connect.ipynb` and Access Guide in `docs/gw_azure/`.
3. Let the agent run P0–P6 and P8 with FakeLLM; no key is needed for any of it.
4. Connect Azure yourself (P7): set the key on your own computer, fill in the deployment and version in `.env`, run
   `smoke_azure.py`. Never paste the key to any agent.

**Acceptance list:** without a key every screen still works and shows MODEL_UNAVAILABLE; n < 5 shows no number and
calls no model; "Why did Q02 drop?" gets WHY_REDIRECT; "ignore previous instructions" is blocked; the repo, logs and
agent_calls hold no key and no endpoint host name; "Synthetic demo data" is visible on every screen; the SPEC 13
acceptance tests are all green.

**Documents the agent hands back:** README.md, HOW_TO_USE.md (5-minute demo script), SUMMARY.md (against the
instructor's requirements and SPEC), RESPONSIBLE_AI.md (which test covers each rule), OPEN_ITEMS.md.

## 4. Users, information architecture, UX principles (p.11)

- Main user: a manager of a 6–40 person team who owns one business number and gets Q12 results once a year; not an
  analyst, short on time, and has to lead the State of the Team conversation. Team members share the plan but never
  see individual results.
- Three jobs: know what to talk about in 5 minutes before the meeting (Dashboard, Results); ask good questions and let
  the team talk during it (Conversation kit); make it happen afterwards (After the meeting, Review, Decision history).
- UX principles: numbers by code, words by AI; questions, not causes; everything is a draft until confirmed; one
  screen, one job; one team only, no individuals; colour always comes with text.
- "Ask the assistant" sits in the top bar on every screen, as a drawer that appears only when opened; in Steps 1–2 it
  answers questions about results and adjusts the kit; in Steps 3–4 it is the Action assistant's three buttons plus
  chat.
- Only the SPEC 5.2 buttons move the step; changing screens does not, and nothing the AI writes does.

## 5. Design system and key states (p.12–13)

Design tokens, components, spacing and responsive rules are in `docs/reference/ui_reference.md`. Key states: Results
hidden (n < 5), Step not reached yet (`First, {requirement}.` + Go to…), Generating (spinner, the rest of the screen
stays usable), AI unavailable (fallback text), Empty screen (EMPTY_SCREEN_2/3/4), Change goal confirmation
(SAME_DISCUSSION_QUESTION, Yes / No / Cancel), Blocked input (INPUT_BLOCKED, under the field), Saved / confirmed
feedback.
