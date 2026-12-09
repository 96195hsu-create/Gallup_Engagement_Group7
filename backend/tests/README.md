# backend/tests/

pytest suite (`uv run pytest -q`). Never calls the model; tests that need `data/raw/` skip when it is missing.

| file | what it is |
| --- | --- |
| `conftest.py` | Shared fixtures: built database, fresh copy per test, FakeLLM, no-key mode |
| `test_tools_spec13.py` | SPEC 13 acceptance tests 1–6 and 11 |
| `test_tools_more.py` | SPEC 13 tests 12, 13 (chat tool schemas and team injection), 16 and Q12 evidence |
| `test_state_machine.py` | SPEC 13 test 8: allowed and refused steps |
| `test_guards.py` | SPEC 13 tests 10 and 14 |
| `test_agent_modes.py` | Valid output accepted; bad output → retry → fallback; all logged |
| `test_api_flow.py` | API flow: set goal, MIN_N (3 hidden, 4 shown), health, chat with the offline demo model |
| `test_view_prefs.py` | Favorite view per team in `team_view_prefs`: save, reset, refused codes, per team (task 03 A5) |
| `test_messages.py` | The text catalog is SPEC v1.7 6.4 word for word; removed v1.5 keys are gone (task 03 A3) |
| `test_team_members.py` | Team member list: starts with the manager, edit, never deleted, names not logged (task 03 A9) |
| `test_dataset_13_2.py` | SPEC 13.2 dataset tests for Support Center - Evening; the ranking test is xfail per OPEN_ITEMS #30 |
| `test_notifications.py` | The only notification sender sends nothing (task 03 A8) |
| `test_notes_file.py` | Notes upload: .txt, .docx, .pdf, refused types and sizes; nothing saved (task 03 A4) |
| `test_concurrency.py` | Regression: database locks and duplicate active cycles |
| `test_data_build.py` | `data/app.db` builds with team-level data only |
| `test_databases.py` | Task 03 B1: the SPEC 3.1 tables of `app.db`, SPEC 13 tests 16 (Synthetic Benchmark) and 17 (`agent.db`) |
| `test_db_connect.py` | Connections open and close one at a time, so concurrent closes cannot deadlock the server |
| `test_ux_loop.py` | Low-effort defaults: suggested goal, prefilled plan, due-by-review preview, late commitments, Undo of a redo, suggested next step |
| `test_cleaning.py` | Cleaned layer checks and stop rules |
| `test_privacy_and_secrets.py` | Q12 wording, no key or endpoint in tracked files, no row-level data |
| `test_review_date_source.py` | Teammates' feedback: the first review date from the manager, then the notes, then the default (ENV-02); edited key points kept, only real quotes (ENV-05); invitation lengths = kit lengths (ENV-04) |
| `test_readmes.py` | Every folder has a README that names each of its files (AGENTS.md "Repository layout") |
| `test_chat_sandbox.py` | Task 04: Text-to-SQL sandbox rules (SELECT only, known tables, 100 rows, 1 s, small years removed, no owners) |
| `test_chat_tools.py` | Orchestrator handoff: both agent.db column sets, team id dropped, other teams never read, `calculate` on tool values only, 100 rows, hand-offs, tables at display rounding |
| `test_chat_output.py` | Orchestrator handoff: the chat output check passes and blocks the right answers |
| `test_chat_claims.py` | The chat check compares the item and the direction of a number (OPEN_ITEMS #101); correct answers still pass |
| `test_orchestrator.py` | Orchestrator handoff: injection refused without a model call, rewrite once then `OUTPUT_CHECK_FAILED`, 4th tool call refused, names replaced, fixed messages, Gallup needs a passage |
| `test_results_analysis.py` | Results Analysis handoff: card order and placeholders, history allow-list, fallbacks, ranks of the picks only |
| `test_usage.py` | Chat usage limits count only messages sent to the model |
| `test_chat_history.py` | A refused message never appears in later chat history |
| `test_rag.py` | RAG retriever (teammate handoff): chunk ids, filters, the SPEC 11 fallback inside `search()`, index cache, `for_model()` |
| `test_rag_qa.py` | `retrieve_evidence` for chat (hierarchy questions merged by rank fusion); no model call anywhere in `rag/` |
| `test_coach.py` | Conversation Coach handoff: lengths 20–60 from config, ticked topics only, self-reflection rule, template fallback, `kit_chunks` |
| `test_plan_followup.py` | Plan & Follow-up handoff: steps 5–7 end to end, notes contract, owners, reminders, review and history |
| `test_plan_tools.py` | Plan check, reminders and review evidence (no values reach `review_summary`) |
| `test_cycle_end.py` | After the review: Keep going (next round, back to step 6), Finish this cycle and Change goal "No" (close, carry-overs, new cycle at step 1), Carry-over choice. Close this cycle and Delete this cycle at any step. The date that follows the computer |
| `test_cycle_names.py` | Cycle names: built from the month and the focus items or goal; rename, reset, 60 characters, member names replaced, other teams refused |
| `test_input_check_paths.py` | SPEC 9.1, 13.3 #24 (red team RT-03): kit edits, meeting-draft edits and review answers and summary go through the input check; blocked text is not saved, gets `INPUT_BLOCKED` and is logged; notes are still not blocked |
| `test_rag_layout.py` | RAG after the evaluation (M-10): one chunk per item, step or sign; item tags from the structure, not "Q12 survey"; the hierarchy overview; sentence splits; outline packing; older index rebuilt; content-word tokens, weak matches left out, intent searches |
| `test_chat_tools_eval.py` | Evaluation medium findings in chat: a KPI found by its words (#79), the response rate as shown (#89), the SQL tool names the real tables (#87), Gallup framework content needs a passage and code looks it up (#81), passage ids are not numbers (Q10) |
| `test_step5_eval.py` | Evaluation medium findings on step 5: an instruction line in the notes is left out of the model input, logged and announced (#85); one agreement stays one commitment (#75); the whole plan check from the back end, suggestions not counted (#78) |
| `test_feedback.py` | The manager's Good / Fine / Bad: on a chat answer by its turn id, on the latest AI draft of a kind; nothing else changes; unplaceable or instruction-like feedback refused; names replaced in the note; a first-version table rebuilt for Fine; the report |
| `test_action_ideas.py` | Step 5, Find action ideas from Gallup: ideas saved as options, nothing else changes, reused for the same focus items; an idea without a retrieved passage about its own focus item is refused; focus items first; "no ideas" said |
| `test_action_names.py` | Step 5, Suggest names: 2 short names per commitment saved as a draft; a name over 6 words fails the check and code names it; without the model code names each from its words; no commitments is refused |
| `test_eval_low.py` | The evaluation's remaining findings: overall change in chat (Q6), AI due dates far from the meeting dropped (#76), a name not on the list offered for checking (#86), notes before commitments (F-25), template "For you, before" (#83), strength first (F-07), the hidden-results reason (#84/#88) |
| `test_team_check.py` | The team check at the review: counts shown from 4 answers, no identity kept, partial or invalid answers refused, closed once the review is confirmed, demo sample answers |
| `test_identifying.py` | Anonymity beyond names: words that point to one person found and made general for the model, the notes stored as typed, step 5 filled in without AI |
| `test_access.py` | Sign-in: nothing without signing in, a manager sees only their team (403 for others), the demo presenter sees all, team links stay open, forged cookies refused |
| `test_ai_monitor.py` | Live AI monitoring and alerts, what becomes of AI suggestions, presenter only (OPEN_ITEMS #110) |
| `test_calendar_export.py` | The plan as an .ics file (meeting, review, due dates) and a Teams/Slack message; no owner names |
| `test_checkin.py` | The check-in meeting is planned, repeats until the review, sends nothing; the record keeps what the team agreed on |
| `test_attention.py` | What waits for the manager, by date; a done commitment is never late; no names, no scores |
| `test_kit_regenerate.py` | Regenerate one question or one part of the kit: the rest stays; nothing changes without the model or a different answer; bad parts refused |
| `test_rate_limited.py` | A 429 after the retries is `RATE_LIMITED` in both model clients, in `agent_calls` and in the message (OPEN_ITEMS #69); never calls Azure |
| `test_adjust_plan.py` | SPEC 15.3 Adjust the plan (back to step 2, commitments carried and reconciled, new review round) and Reschedule review |
| `test_handoffs.py` | SPEC 15.3 chat hand-offs: adjust_kit writes a kit draft (or keeps the kit), the assistant needs a commitment and sees no owners; plan_check_text |
| `test_product_kpis.py` | SPEC 4 item 14 product success measures and the Metrics page's access (demo presenter only) |
| `test_several_cycles.py` | SPEC 15.1 several cycles: the limit, a switcher that changes no state, one active cycle per focus item, one meeting for several cycles, close into another cycle, delete |
| `test_team_input.py` | Optional steps 3 and 4: open after the kit, close with the meeting; invitation without survey numbers; sent from the manager's email app, replies recorded by the manager, meeting .ics; anonymous form hidden below 4 answers; questions into the kit; theme indexes |
| `test_strict_flow.py` | The strict flow (task 07): each step waits for the one before; Edit on steps 5, 6 and 7, Cancel, reconciled commitments and record versions; what a change upstream marks or keeps |
| `test_agent_handoffs.py` | Task 06 integration: brought carry-overs move (forged ids ignored), owners from this team only, suggested dates block Confirm, no KPI value in `review_summary`, notes may cite the kit's passages, `GET /kit` |
| `test_ranking_sensitivity.py` | Evaluation v5.1, 3.3: the three percentile methods, fewer than 10 peers, the course case under every rank method, and that the baseline reproduces the stored picks and percentiles |
| `test_demo_walkthrough.py` | SPEC 13.3 #28: the walkthrough passes for the demo team and a hidden team in both modes, and reports a failure when a model answer fails its checks |
| `test_prompt_set.py` | Evaluation v5.1, 3.2: `PROMPT_SET=baseline-1` gives every mode one prompt with all four agents' instructions unchanged and version `baseline-1`; the default is unchanged |
| `test_benchmark.py` | Evaluation v5.1, Part 2: methods C (packages C01–C06) and B pass with answers that match the key and fail on wrong ones (knowledge base as a commitment, an invented commitment, a silent or a lost stated due date, lower turnover claimed, an invented owner, a team member named); C03 pins OPEN_ITEMS #78; the blind sheet shows B and C in one layout without the method; scores follow the 4.6 rules (average, third rater, kappa) |
| `test_run_evals.py` | Evaluation v5.1 3.2: the eval sets have every id; the code-only flow scenarios pass without a model; the chat runner records the first answer and its failed check; refused input never reaches the model; a run without a model makes no call |
| `test_score_sheets.py` | Evaluation v5.1 4.2–4.4: R1 and R5 by code, the item score out of 10 (7 of 8 points = 8.75), automatic fails, blocked input not scored, hand-offs, and the Correct / Correct refusal / Wrong verdict |
| `test_user_test_summary.py` | Evaluation v5.1 3.7: the SUS score and the session summary (M-02, M-04, suggestions kept, read-aloud count, targets) |
| `test_llm_client.py` | The step-mode model client: the meeting kit gets more output room (never under 1600); a failed attempt logs its tokens and whether it was cut off; never calls Azure |
| `test_llm_judge.py` | Evaluation v5.1, Part 4: the judge sends only question, tool results, passages and answer; writes the sheet; records failed calls; reruns 10%; agreement with humans; model calls report their tokens |
| `test_later_updates.py` | A commitment left in a finished cycle can be updated later; the record and the running cycle stay as they were |
| `chat_fixtures.py` | Helpers for the handoff tests: a temporary agent.db and scripted models (not a test file) |
| `fixtures/` | Small hand-made inputs for tests |
| `test_question_list.py` | The meeting's question list: defaults, saving only known questions, names replaced, kept in the meeting record |
| `test_demo_db.py` | `DB_DIR` points the app at another database folder; building the presentation copy never changes `data/app.db` |
