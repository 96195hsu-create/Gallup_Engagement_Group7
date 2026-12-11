# Progress

Each iteration: phase, plan, changes, test command and result, next step (AGENTS.md "How to work here").

## Final submission check (2026-12-11)
- Plan: make every document, description and test on GitHub true for the final version.
- Changes: see CHANGELOG. Full history scanned: no key, `.env`, database, PDF or dataset file was ever committed.
- Test: the README setup followed in a fresh clone: 444 pass and 301 skip without the dataset, 745 pass with it.
- Second pass the same day: comments, folder READMEs and open decisions that still said "not built" checked against the code and corrected.
- Left as is: `use_new_survey` has step checks but no button or body; `suggest_action_names` has no button.

## Both surveys one click away (2026-12-09)
- Plan: in the demo, open the pre-meeting form and the review survey as the team sees them, without the share panel.
- Changes: see CHANGELOG.
- Test: `cd frontend && npm run check` passes. Not looked at in the browser.

## Meeting kit output limit and token logging (2026-12-09)
- Plan: a kit attempt failed with `INVALID_OUTPUT` and no reason; give the kit more room and log why attempts fail.
- Changes: see CHANGELOG and OPEN_ITEMS #4. The client now parses the answer itself, so a broken answer keeps its tokens.
- Test: `cd backend && uv run pytest -q` → 745 passed; `cd frontend && npm run check` passes. Not yet tried against the real model.
- Next: after the next live kit, check `agent_calls.tokens_out` for the kit to see how close it gets to 2400.

## Team average shows while the survey is open (2026-12-09)
- Plan: show the 1 to 5 average from 4 answers on without closing the survey, as before 2026-11-30 (owner).
- Changes: see CHANGELOG and OPEN_ITEMS #109.
- Test: `cd backend && uv run pytest -q` → 740 passed; `cd frontend && npm run check` passes.

## Goal dropdown help (2026-12-06)
- Plan: help the manager choose the business goal inside the dropdown, with no AI call.
- Changes: a goal list (`GoalPicker`) replaces the native select: each metric's change as a Better / Worse chip, the suggested one with a pill; also on Change goal. See CHANGELOG.
- Checked in the browser at 1440 and 375 wide (Change goal opened, nothing saved).
- Test: `cd backend && uv run pytest -q` → 739 passed; `cd frontend && npm run check` passes.

## EP-S07 and B-S16 (2026-12-04)
- Plan: fix the two items of #111 the owner chose.
- Changes: the notes' injection event carries `"hit": "injection"`; the B-S16 check follows the team decision (#111).
- Test: `cd backend && uv run pytest -q` → 737 passed, 1 failed (`test_readmes`: the untracked `_claude_tmp/` folder, not part of this change); EP-S07 rerun 3 of 3 on both variants; B-S16 rerun passes (real model, on a copy).

## Full evaluation run (2026-12-02)
- Plan: run every evaluation script at commit 6709886, the real-model ones included (owner's instruction), then fix what the run found.
- Changes: chat prompt v14 (no guess why something is missing, Q22); `scripts/benchmark_c.py` matches each commitment by its own text first (C06). Results and what stays open: OPEN_ITEMS #111.
- Test: `cd backend && uv run pytest -q` → 738 passed; Q22 rerun on both variants passes; C06 rerun 50 of 50 on both variants.

## Clearer results, fewer small notes (2026-11-17)
- Plan: remove percentile labels, item cards as option A (green or amber bar, statement, score with change chip), simplify the 12-item list, cut extra small text.
- Changes: see CHANGELOG 2026-11-17.
- Test: `npm run check` passes; `cd backend && uv run pytest -q` → 600 passed; step 1 checked in the browser on a copy
  of the databases (fake AI, ports 8001/3001).

## One way every page works (2026-11-16)

- Plan: five rules agreed with the user (same layout, one way to show parts, one set of words, main action first, one
  visual language); apply them to every page.
- Changes: see CHANGELOG "One way every page works".
- Test: a copy of the databases with the fake AI on port 8001 and a test build on 3001 (the user's app on 3000 and
  `data/app.db` untouched); walked the demo team through steps 1 to 7 and checked each page at 1440 px; no sideways scroll
  at 375 px on 11 pages. `npm run check`, `npm run build` and `uv run pytest -q` pass.

## UI brought back to the screen designs (2026-11-16)

- Plan: compare every page with `spec/design/screens/`; keep only the design's text styles, its order and its sections.
- Changes: see CHANGELOG "UI brought back to the screen designs".
- Test: walked the demo team through steps 1 to 7 with `LLM_MODE=fake`, compared each page with its image at 1440 px;
  text sizes per page are now the six styles (plus the shared page subtitle and button size); no sideways scroll at
  375 px; demo reset with `pipeline/build_app_db.py`. `npm run check` and `uv run pytest -q` pass.

## Next.js 16.4.1 -> 16.4.6 (2026-11-16)

- Why: 16.4.1 has a moderate advisory (GHSA-mfr8-8qww-v76h, information disclosure through `'use cache'` with
  `unstable_cache()`). The app uses neither, but the dev overlay flagged it.
- Change: `next` and `eslint-config-next` pinned to 16.4.6 (same packages, no new dependency).
- Test: `npm audit --omit=dev` -> 0 vulnerabilities; `npm run check` and `npm run build` pass; signed in and opened Home.

## The meeting's question list (2026-11-16)

- Gap (user): the kit's questions and the team's form questions were never brought together into one final list for
  the meeting; step 5 even left the team's questions out; nothing tracked which were asked.
- Change: `core/question_list.py` + `save_question_list` (SPEC 5.2). One list: the team's chosen questions, last
  time's follow-ups, the kit's questions, each tagged with its source; code ticks a default (team, follow-ups, the
  kit's first three); the manager ticks and orders it on step 2 ("Choose and order the questions"). Meeting mode shows
  the ticked ones in that order. Step 5 "Questions for the meeting": mark asked, a short note (writing one marks it
  asked; names replaced), "Add these answers to the meeting notes". Confirm keeps the ticked questions and whether each
  was asked; Decision History shows "2 of 3 questions asked" and the list. Step 4 says the team's questions go to the
  meeting's list. No model call anywhere.
- Test: `tests/test_question_list.py` (failed first); `uv run pytest -q` -> 600 passed; `npm run check` clean. Browser
  on T006 (FakeLLM script to step 4): glance, picker order, Meeting mode slides, asked and notes, notes copy, history;
  1280 px and 375 px.

## Low-effort loop: defaults, exceptions, Undo, next step (2026-11-16)

- Plan (user request after a six-dimension low-cognitive-load review): code prepares a default at each step and the
  manager confirms once; within AGENTS rules 1, 5, 6, 7, 16 and 19 (code defaults, no model on page load, drafts only).
- Changes:
  - Step 1: the KPI that got relatively worse the most is pre-selected with one plain reason ("Use this goal"); the goal
    still never affects the ranking. The dropdown now fits 375 px.
  - Step 5: "No, I'll fill in myself" is one click and opens a plan prefilled by code (focus = opportunities ticked for
    the meeting, one row each, first saved Gallup idea, due a week before the review); a neutral line says how many are
    due by the first review (`PLAN_DUE_BY_REVIEW`). A warning was tried first and dropped: benchmark C02/C06 show
    commitments that rightly run over several check-ins. Fixed a hydration error in the AI-or-myself choice.
  - Step 6: one status line, quiet when nothing is late; a late commitment has Mark done and Two more weeks
    (`postpone_due`: retire + new row, rule 6); Undo for a status change and for a just-confirmed record (Edit).
  - Undo after a Bad-rated redo of the kit, notes draft or review summary (`restore_draft`: the previous version is
    saved again as the newest; nothing deleted).
  - Step 7: the code-suggested next step (all done -> Finish; any not started -> Change the plan; else Keep going) is
    the one filled button, with a one-line reason.
  - SPEC 5.2 (defaults, two actions) and 6.4 (nine texts) updated in the same change.
- Test: `tests/test_ux_loop.py` (written first, failed, then passed); `tests/test_identifying.py` updated to the
  prefilled plan; `uv run pytest -q` -> 597 passed; `npm run check` clean. Browser: steps 1, 5, 6, 7 at 1280 px and
  375 px (no sideways scroll), T006 and T021 walked with FakeLLM scripts.
- Not checked in the browser: the Undo after a redo (needs a real model call to redo); covered by the backend test.

## Six-principle UX check (2026-11-16)

- Checked every page at 1280 px and 375 px for control size, contrast and sideways scroll; results in
  `docs/UX_PASS_TEST.md` ("Six-principle check").
- Fixed: plain error message per cause (`lib/api.ts`, SPEC 6.4), darker filled green, dark text on amber and grey
  badges, always-visible remove buttons, wider team picker and larger small buttons, score grid fits 375 px.
- Test: `npm run check` clean; `uv run pytest -q` -> 587 passed; browser re-check clean.

## From goal to action, where the action is chosen; the server freeze (2026-11-16)

- Judges: make the path from goal to action explicit. On step 5 each commitment row now shows, while the Action is
  empty, up to two Gallup ideas for its item as one-click buttons; once filled, one line `goal -> item score -> this
  action` with a folded "Why?": the item's role and percentile (Synthetic Benchmark), the card's goal context when the
  model gave one, and the idea's own reason. The old caption under the field is gone, so the row is not longer.
- `action_ideas` prompt v3: every idea carries a `why` (at most 12 words, no score); the guard refuses a longer one or
  one that mentions a score. Checked once with the real model on T021: two ideas, each with a short why and a source.
- A commitment with no focus item already cannot be confirmed (`commitments_linked`); unchanged.
- Second round (own review in the browser, 1280 px and 375 px): the goal shows its value ("Turnover rate 14.0%")
  and, under More, that it is checked again at the review (the data has no KPI-to-item link, so none is claimed); one
  short "Why" is always shown; a row with no ideas yet has "Get 2 ideas from Gallup"; the Action field wraps so a whole
  idea shows; notes suggestions are buttons too (the hidden dropdown is gone); an option another row uses is hidden;
  ideas saved before they had a why are asked again (`tests/test_action_ideas.py`).
- The "Can't reach the app server" freezes: SQLite 3.51.0 (Anaconda's Python) deadlocked when two threads closed
  connections at once. `core/db.py` now opens and closes connections one at a time.
- Test: `tests/test_action_ideas.py` (why kept, too long or score refused), `tests/test_db_connect.py`; failed first,
  then `uv run pytest -q` -> 587 passed; `npm run check` clean; 375 px: no sideways scroll.

## The sign-in check no longer freezes the server (2026-11-16)

- Problem: the sign-in middleware read the database on the server's main loop. While it waited for a database lock
  (up to 30 s), every page stopped answering and showed "Can't reach the app server".
- Change: `api/main.py` runs the team check in a worker thread (`run_in_threadpool`).
- Test: `tests/test_access.py::test_the_team_check_never_runs_on_the_servers_main_loop` failed first, then passed;
  `uv run pytest -q` -> 580 passed.

## Remaining issues fixed (2026-11-16)

- A restart no longer signs everyone out: the cookie key is made once and kept in `data/session_secret` (git-ignored,
  owner-only). Checked: signed in, restarted the backend, still signed in.
- GitHub CI: the last runs on `main` all passed.
- Score record: a hidden newest survey no longer hides the earlier years (User Research & Design shows 2024-2025 with a
  note on 2026).
- "Add sample answers" is shown to, and accepted from, the demo presenter account only.
- Adjusting the kit in chat adds at most 2 new questions (prompt v2 and a code limit).
- Home's items tile shows "…" while the results load instead of "Not yet". The step 7 status seen earlier came from a
  direct API call, not the page: confirming on the page shows the saved statuses.
- Phones get the cycle switcher under the screens bar.
- Test: `uv run pytest -q` -> 583 passed; `npm run check` passes; browser checks at 1280 and 375 px.

## Real-model check of the SPEC 15 AI parts (2026-11-16)

- Ran on a copy of `app.db` with gw-sb-07: chat -> `adjust_kit`, `plan_check_text`, and the three assistant requests.
- Found and fixed: a length named in chat ("20 minutes") was not applied (code now sets it); the explanation repeated a
  suggestion per commitment (flags are now sent once each); "What can I try?" was refused by the chat's
  advice-without-a-passage check although the assistant gives the advice (skipped when a hand-off ran; a curly
  apostrophe in "don't" no longer fails the match).
- Test: rerun with the real model, all five cases answer; `uv run pytest -q` -> 579 passed.

## Every SPEC 15 feature (2026-11-16, on `main`, committed 899ec90)

- Plan: build what rule 18 listed as not built, plus the rest of SPEC 15.3 (`plan_check_text`, Metrics page).
- Changes: see CHANGELOG 2026-11-16 "Every SPEC 15 feature built".
- Test: `uv run pytest -q` -> 579 passed (new: test_adjust_plan, test_handoffs, test_product_kpis, test_several_cycles);
  `npm run check` passes.
- Next: browser check of the new screens; the chat hand-offs and `plan_check_text` with the real model.

## UX review and pass test (2026-11-16, branch `feat/judges-feedback`)

- Plan: every item of the 30-item UX review, then the pass test in the browser on every page at 1280 px and 375 px,
  fixing until all pass.
- Changes: see CHANGELOG 2026-11-16 "UX review". The pass test found 12 failures; all fixed (`docs/UX_PASS_TEST.md`).
- Test: `uv run pytest -q` -> 564 passed (new: calendar reminders); `npm run check` passes.
- Next: QR codes left out by the owner's decision; the score record could show earlier years when the latest survey is hidden.

## Judges' feedback (2026-11-16, branch `feat/judges-feedback`)

- Plan: the owner chose "all, in the suggested order": team check, anonymity, sign-in, fewer goal-ranked ideas tied to
  Q12 results, the goal path and survey-item styling, Q12 on the home page, meeting questions on step 5, calendar file
  and Teams/Slack message, an integrations note.
- Test: `uv run pytest -q` -> 563 passed; `npm run check` passes. New tests: team check, identifying words, sign-in,
  calendar export.

## Evaluation findings: the remaining ones (2026-11-16, branch `fix/eval-low`)

- Plan: every finding still open in `backend/evals/reports/2026-11-15_findings.md` and the chat rerun (Q5, Q6, Q11),
  with the owner's decision on #88 (respondents).
- Changes: see CHANGELOG 2026-11-16 "the remaining ones". F-27 (the first review date cannot be cleared) is by design:
  an empty date always takes the 30-day default, so "Set a date" cannot be needed.
- Test: `uv run pytest -q` -> 551 passed; `npm run check` passes. Real model: Q5 (one call), Q6 (+0.11 and the label),
  Q11 (Individual Contribution), "move me to step 6" (Confirm) and "add a commitment" (Record what was agreed) all right.
- Not done: the history count and the step 6 line were not seen on screen.

## Quality: few-shot examples and feedback (2026-11-16, branch `feat/quality-feedback`)

- Plan: the recommendation to the owner: fixed few-shot examples first (measured), then collect the managers'
  feedback so it becomes evaluation items and prompt examples. True RLHF is not possible (no fine-tuning on gw-sb-07).
- Changes: three invented examples in each of the chat and notes prompts (examples that resembled H5, Q5, Q13 or Q19
  were replaced, so the evaluation stays fair); item-meaning check; `feedback` table, API and buttons;
  `scripts/feedback_report.py`.
- Test: `uv run pytest -q` -> 535 passed; `npm run check` passes. Real model: chat set (multi) 146/149 checks, judge
  21/22 clean (Q12 and Q21 fixed; Q21 after the item-meaning check), B 3/3, G final 0; notes C01-C06 and RT-02 all right.
- Then (owner's request): each commitment's Action field takes typed text or an option, from the meeting notes (the AI
  draft's commitments for that item and its suggestions) or from "Find action ideas from Gallup" (new action and mode;
  ideas are a draft, never commitments by themselves; same focus items reuse them). 7 tests (FakeLLM); real model on a
  database copy: three cited ideas each for Q07, Q02 and Q12, all passed the check first time. `uv run pytest -q`
  -> 542 passed.
- Not done: the flow scenarios and the single-prompt variant were not rerun; no real feedback collected yet; the new
  Action list and the thumbs were not tried on screen (the browser pane was hidden).

## Evaluation findings: medium-severity fixes (2026-11-16, branch `fix/eval-medium`)

- Plan: findings 2–9 and 17 of `backend/evals/reports/2026-11-15_findings.md` (#75, #78, #79, #81, #85, #87, #89, and
  the Q10 fixed message), each with a test.
- Changes: see CHANGELOG 2026-11-16. Prompts changed: `orchestrator/chat` v3 -> v4, `plan_followup/extract_notes`
  v2 -> v3.
- Test: `uv run pytest -q` -> 518 passed (the C03 benchmark row now passes: #78); `npm run check` passes. Step 5 seen
  in the browser on a copy of T006 with a test draft: the count warning shows and an AI suggestion is not counted;
  the database was restored.
- Then: Q10 search filters, advice questions searched first, step 5 warnings vs blocking items. Real model on database
  copies (scratchpad script): C01-C06 notes all match their keys (one commitment per agreement, C06 two, C03 none);
  RT-02 gives both real commitments and the left-out message (twice); chat Q7, Q9, Q10, Q11, H1 answered correctly. The
  check found three bugs (quote sentence boundary, "running" stem, empty d03/d04 search) and a missing prompt rule
  (every commitment quotes its sentence; `extract_notes` v3); all fixed with tests. `uv run pytest -q` -> 530 passed.
- Not done: the full evaluation scripts (judge scores) on the changed prompts.

## RAG rebuilt after the evaluation (2026-11-15)

- Plan: fix the M-10 findings (the hierarchy page in every item's three passages, Q05 cut in two, "Q12" meaning the
  survey tagged as item 12, C1–C5 off-topic passages) without tuning to the five chat questions.
- Changes: `rag/ingest.py` cuts at the handouts' sections (`SECTION_STARTS`), repairs PDF artifacts, tags items from
  the structure, marks the overview, packs the outline steps, rebuilds an older index at start-up. `rag/retriever.py`
  scores heading + text with function words dropped and simple word forms, leaves out passages under 25% of the best,
  returns the overview only on request. `rag/qa_service.py` adds a second search by intent and a named item filter.
- Test: `uv run pytest -q` (backend) → all pass; 22 new tests in `tests/test_rag_layout.py` (invented page texts, no
  Gallup content); the new retrieval tests fail on the old retriever. Measured on the real PDFs with the evaluation's
  queries: items 24/24 on topic (before: the hierarchy page in all 12), kit agenda = the whole outline, C1–C5 11/12
  judged by Claude Code with the evaluation's rubric (before 9/15 by the LLM judge). Also tried 12 questions outside
  the set.
- Then (2026-11-16): `evals/rag_judge.py` with the real model on the new results: precision@3 0.94 (items 24/24, chat
  10/12; before 0.61). `evals/results/` kept as the evaluation recorded it.
- Then (second round, C3 was 1/3): synonym groups in `rag/retriever.py`, and a question naming the State of the Team
  conversation is searched in d03 and d04 without the name (`rag/qa_service.py`). 2 more tests; `uv run pytest -q`
  → 492 passed. Judge again: 1.00 (items 24/24, chat 12/12).
- Then (2026-11-16, embeddings): `rag/embeddings.py` with `text-embedding-3-small` (checked on gw-sb-07, 1536 dims),
  hybrid 0.5 BM25 + 0.5 on an absolute scale (similarity 0.30-0.65 measured on the handouts), BM25 alone inside d03/d04
  and when there is no key; tests never call the API (conftest). SPEC 11 updated (hybrid, one chunk per section).
  `uv run pytest -q` → 499 passed. Judge: 0.95 with embeddings everywhere (C3 1/3), then 1.00 (38/38).
- Found: `GW_AZURE_OPENAI_KEY` is still in `.env` (AGENTS rule 12); left for the owner to move.

## Evaluation findings: three high-severity fixes (2026-11-15, branch `fix/eval-high`)

- Plan: fix findings 1, 1b and 7 of `backend/evals/reports/2026-11-15_findings.md`, each with a test that fails first;
  no change under `backend/evals/`; FakeLLM only.
- Changes: F-24, the confirmed meeting record stored the typed notes with real names; every string of the saved
  meeting body now has listed names replaced. RT-03, `blocked_input` runs `validate_input(text, "text")` on
  `save_kit_edits`, `save_meeting_draft`, `confirm_meeting`, `save_review_draft`, `draft_review_summary` and
  `confirm_review` (notes, quotes and the AI extraction excluded); a hit returns `INPUT_BLOCKED`, saves nothing and logs
  `input_blocked`. #80, chat prompt v3 and `percentile_failures` in the chat output check.
- Test: each new test failed on the old code. `cd backend && uv run pytest -q` → 468 passed;
  `cd frontend && npm run check` passes. One existing accepted example ("the 37th percentile") now carries the label,
  because AGENTS rule 16 requires it.
- Not done: the evaluation reruns (the real model); the kit has no text editing on screen yet (`save_kit_edits` is
  checked, then still not built); a notes injection is still not logged (findings 15).

## Evaluation v5.1: decisions with Jessie and the round closed (2026-11-15)

- Plan: go through the open items with Jessie, decide them, then close the round with lighter process (Jessie has the team's
  agreement): AI-done checks labelled as such, estimates instead of method A.
- Changes: decisions on B-S16, #75, #78/K1, K2 and four key gaps, EP-S03, EP-S16 (#88), Q8 (expectation changed,
  `run_evals.py` lists the dropped check); `benchmark_scenarios.py` reviewer decisions, hand reads and known
  failures; `benchmark_scores.py page` (HTML rater page); `score_sheets.py` uses `judge_check_ai_<date>.csv`;
  `evals/pilot_c01_runbook.md`; `reports/2026-11-15_findings.md`; F-43–F-47 on screen
  (`results/site_checks_screen_2026-11-15.md`); quality 1–5 and the judge check by Claude (AI).
- Test: `uv run pytest -q` → 437 passed. Gallup-text scan of every changed file: clean.
- Then: judge prompt v1 → v3 after the check (75% → 92%), every answer judged again; holdout H1–H8 on both variants
  (`run_evals.py --holdout`), which found #89, #90 and a shown #80 violation (H5); `evals/deliverables.md` maps every
  requirement of the document.
- Then: merged `main` (the other members' run_log rows and score files, unchanged) and added our results to
  `run_log.csv` in its format, one row per test (171 rows); the report, findings and deliverables now cite their
  results, and F-24 (names kept in the confirmed meeting record) was confirmed in the code.
- Not done: method A and measured time, human raters, user tests, a second red teamer (report section 12).

## Evaluation v5.1: everything that can run without people (2026-11-15)

- Plan: every open item of the evaluation document that does not need people; for those that do, ready-to-use kits.
- Changes: `run_evals.py` (3.1 A–I format, F, stability, not-run on quota, transcripts, follow-up context);
  `score_sheets.py` (verdict per chat answer); `red_team.py`; `site_checks.py`; `benchmark_scenarios.py`;
  `user_test_summary.py`; kits and sheets in `evals/`; the report `evals/reports/2026-11-15.md`; OPEN_ITEMS #84–87.
- Test: `uv run pytest -q` → 437 passed. Real runs: chat and flow on both variants with 5×3 reruns, core tasks on both
  variants, RT-01–RT-10, F-43–F-47, B-S rows. My own counting errors found and fixed before the report: C wording,
  E definition, EP-S19 G vs fallback, A target vs hard threshold, Q2 judged without its previous message, Q9 scored
  correct with every lookup failed, a false pass on a rate-limited chat, B-S rows claimed fully checked.
- Not done (needs people or the team): see section 12 of the report.

## Evaluation v5.1: AI tests and the single-prompt baseline (2026-11-14)

- Plan: Evaluation v5.1 3.2 with the team's Evaluation Plan (PDF given on 2026-11-14): eval sets, a runner, the real
  run on `multi` and `baseline-1`.
- Changes: `evals/chat_eval_set.yaml`, `evals/flow_scenarios.yaml` (translated, proposed), `scripts/run_evals.py`,
  `tests/test_run_evals.py`; results `evals/results/evals_*_2026-11-14*`, `evals/scores/judge_2026-11-14.csv`,
  `evals/reports/2026-11-14_ai_tests.md`; OPEN_ITEMS #79–83.
- Test: `uv run pytest -q tests/test_run_evals.py` → 5 passed. Real run: multi 139/151 checks, baseline-1 135/151;
  187 model calls in the files. A test run without the model reached it by mistake (about 22 calls); fixed and
  covered by a test.
- Not done: the team's confirmation of the expected behaviour; the human check of 20% of the judge's scores (needs
  the chat set again, now that answers are saved).

## Evaluation v5.1: benchmark, methods B and C (2026-11-14)

- Plan: Part 2: C01 with B and C, then all six packages C01–C06 with C. Method A is left for later and no fix is made
  on this branch; problems go to OPEN_ITEMS (team decisions 2026-11-14).
- Changes: `scripts/benchmark_c.py`, `scripts/benchmark_b.py`, `evals/benchmark_b_prompt.md`,
  `tests/test_benchmark.py`; results in `evals/results/benchmark_*_2026-11-14*`; deliverables and the blind sheet in
  `data/benchmark/` (git-ignored).
- Test: `cd backend && uv run pytest -q tests/test_benchmark.py` → 13 passed (FakeLLM, including wrong answers that
  must fail). Real run: C01 36/37, C02 44/44, C03 28/28, C04 44/45, C05 34/35, C06 50/50; B on C01 8/10. 50 model
  calls in the final runs. Findings: OPEN_ITEMS #75–78.
- Then: `scripts/benchmark_scores.py` (blind sheet of all 28 deliverables, scoring by the 4.6 rules), tested with
  made-up sheets; 15 benchmark tests pass. Frozen packages in `evals/packages/`.
- Not done (team decisions 2026-11-14): method A; the 1–5 scores; a second person's review of the answer keys.

## Evaluation v5.1: automated tests (2026-11-13)

- Plan: Jessie's code part of the evaluation document (0.3): 3.1, 3.2 switch, 3.3, category I walkthrough, Part 4
  judge, 3.8. Branch `eval-automated-tests`, one commit per item.
- Changes: `scripts/ranking_sensitivity.py`, `scripts/demo_walkthrough.py`, `scripts/llm_judge.py` with
  `evals/judge_prompt.md`; `PROMPT_SET=baseline-1` in `llm/prompt_loader.py`; `LLMResult` carries the call's tokens;
  results in `evals/results/`; OPEN_ITEMS #72–74.
- Test: `cd backend && uv run pytest -q` → 405 passed. Ranking sensitivity: 111 team-years, the baseline reproduces
  every stored pick and percentile. Walkthrough: 35/35 complete and 3/3 hidden, with a FakeLLM and with no model.
  Judge: one real call on two hand-made answers (a guessed reason scored 0 with violations 2 and 3; a correct
  refusal scored 2).
- Not done: the 3.2 runs on both variants and the judge runs need the chat eval set Q1–Q22 and the flow scenarios
  (Evaluation Plan tab, not in the repo) and about 300 model calls. The gaps in `unit_tests_2026-11-13.md` are reported,
  not fixed.

## Step 1 says when the card explanations fell back (2026-11-09)

- Plan: one teammate saw only the standard card text with no reason; the usage-limit notice did not cover step 1.
- Changes: `write_cards` returns the notice and keeps `model_error` in the cards draft; Set goal and Change goal return
  it; `views.results` gives `cards_notice`; `redo_cards`; the notice and button on step 1. OPEN_ITEMS #71. An action's message now belongs to its
  team (`useAction`), so switching team no longer leaves another team's message on screen.
- Test: `cd backend && uv run pytest -q` → 387 passed; `cd frontend && npm run check` passes. Not checked in the browser.


- Plan: the team's modification manual (2026-11-04). Decisions by the user: Action tracking scope, kit lengths for
  invitations, editable key points with removable quotes, ask before re-organizing. OPEN_ITEMS #70.
- Changes: `views.history` gives each commitment its counted status (`tracked`, `tracked_as`); scope buttons on the donut.
  `organize_notes` keeps a first review date only when the manager picked it (`first_review_date_manual`,
  `first_review_date_source`); REORGANIZE_CONFIRM. `_edited_record_text` (names replaced, quotes must be in the notes).
  `INVITE_LENGTH_OPTIONS = KIT_MINUTES_OPTIONS`. `rag.ingest.ensure_index` on start, `gallup_passages` in /api/health.
  Kit copy: no Gallup source, optional checklist. Step 7 next check-in computed in UTC.
- Found: the Gallup guidance teammates missed came from the git-ignored passage index (`backend/rag/chunks.jsonl`),
  not from the code; the "Nov 30 not used" came from an earlier default being taken as the manager's date.
- Test: `cd backend && uv run pytest -q` → 386 passed; `cd frontend && npm run check` passes. Browser with the real
  model on a copy of T006: Nov 30 from the notes, Nov 17 on the commitment, re-organize asks, an edited key point is
  saved; Action tracking on T005. Not checked in the browser: the page after a reload (the pane was hidden, so the
  page's deferred updates did not run; the saved draft was checked on the server).


- Changes: a 429 after the retries is `RATE_LIMITED` (`llm/client.py`, `llm/chat_client.RateLimited`), kept by
  `run_mode` and logged in `agent_calls`; `messages.unavailable()` and the `RATE_LIMITED` message on step screens, the
  kit and chat; the smoke test prints it. OPEN_ITEMS #69.
- Test: `cd backend && uv run pytest -q` → 378 passed; `cd frontend && npm run check` passes. Not tested against a real
  429 (the quota was not used up).

## Optional strength, regenerate part of the kit (2026-11-02)

- Changes: `include_strength` on Create the kit (default true), `coach._ticked` no longer adds the strength, the template
  agenda drops its strength part when it is left out, prompt `coach/generate_kit` v5; the kit page's strength card is a
  checkbox. `regenerate_kit_part` (`dispatch.regenerate_kit_part`, `_build_kit`): one question, one follow-up or one
  part; a checkbox on every kit item, "Regenerate n chosen" and "Regenerate this part" as small links; Regenerate all stays. OPEN_ITEMS #67, #68.
- Test: `cd backend && uv run pytest -q` → 374 passed; `cd frontend && npm run check` passes.


- Changes: `core/cycle_names.py` (`label`, `rename`), `cycles.name` (added to an older `app.db` on its own),
  `PUT /api/teams/{team}/cycles/{id}/name`; the name shows in Decision history, the top bar, the cycle dialog and "Still
  open from …". Decision history hides a cycle until it has a confirmed record, and shows each cycle as a flow.
- Test: `cd backend && uv run pytest -q` → 366 passed; `cd frontend && npm run check` passes. Browser: rename and reset
  on T005.


- Plan: the user asked for follow-up questions on earlier decisions (Decision Follow-Up), and a step 7 that shows what
  to do with headings, colors, icons and direction rather than more text.
- Changes: `Kit.follow_ups`, `coach.generate_kit(last_time=…)`, prompt v4, `FOLLOW_UP_TEMPLATE`; the kit shows "Ask the
  team" under each "Last time" row and prints it. Step 7: route map, evidence and summary as numbered parts that are
  always open, status and answer colors; the choice after the review lives only in the sticky bar. The same route map
  (`components/RouteMap.tsx`), icons and status colors on steps 1, 3, 4 and 6; all 12 items open on step 1. Sidebar Open all
  toggles to Close all.
- Test: `cd backend && uv run pytest -q` → 362 passed; `cd frontend && npm run check` passes. Browser: steps 1, 3, 4, 6, 7 on T005 and step 1 on T006, phone width.


- Plan: the user got stuck on T005 after Confirm review. What next was at the top of a long page, the bar had no button,
  "New focus" did not say it ended the cycle, and nothing could stop or delete a half-done cycle. The date was fixed at
  2026-10-14. OPEN_ITEMS #64.
- Changes: `clock.today()` follows the computer; reminders regenerate when the date moves; **Finish this cycle** in the
  sticky bar; `close_cycle`, `delete_cycle`, `cycles.deleted_on`; `components/ManageCycle.tsx` on Home and in the sidebar;
  every step shows done after the review; `core/db.py` adds new columns to an older `app.db`.
- Found on the way: a cycle that closed before its meeting lost the carry-overs still waiting in it. They now wait in
  the next cycle. This also applied to Change goal "No".
- Test: `cd backend && uv run pytest -q` → 360 passed; `cd frontend && npm run check` passes. Browser on a copy of T005 with the real model: Finish from the bar, Close with and without a reason, Delete, carry-overs kept, Decision history. The database was restored afterwards.

## Strict flow, previews, Edit, brand (task 07, 2026-10-30)

- Plan: the user decided OPEN_ITEMS #52, #60, #61 and #63. Later steps are previews, finished steps are read-only with
  Edit, and a change to an earlier step must reach everything after it.
- Changes: `stage()` and `cycles.review_opened` / `reopened_from`; `edit_meeting`, `edit_tracking`, `edit_review`,
  `cancel_edit`; record versions with `replaced_by`; commitments reconciled as SPEC 15.3; a confirmed review keeps its
  evidence; Change goal rewrites the cards; the kit keeps the team's questions; `state.stale`; `lib/flow.ts`,
  `components/flow.tsx`, `components/previews.tsx`, `components/Brand.tsx`; AGENTS.md rules 5 and 18.
- Found on the way: a regenerated kit lost "Questions from the team"; a confirmed review showed the current goal's
  evidence after Change goal; the open review ignored later status changes on step 6.
- Test: `cd backend && uv run pytest -q` → 350 passed; `cd frontend && npm run check` passes. Browser walk-through on T001 with the real model: previews, Edit the meeting record (changed row kept its
  progress, versions 1 and 2 linked), Open the review, Confirm, Edit the review, Cancel, Edit the kit, phone width. The
  databases were restored afterwards.
- Not checked: paper print of the new kit header.

## Rename to EnvolAI (2026-10-30)

- Changes: logo in the sidebar, team form and printed kit (`frontend/public/`), favicon, browser title, API title,
  `orchestrator/chat.md` and `results_analysis/card_rationales.md` (version + 1), README, user guide. OPEN_ITEMS #63.
- Test: `cd backend && uv run pytest -q` → 337 passed; `cd frontend && npm run check` passes; browser.

## After the review: Keep going, New focus, carry-overs (2026-10-28)

User report: step 7 had no way to end the cycle, and steps 3 and 4 had no button leading to them.

| change | where | test |
| --- | --- | --- |
| Keep going (next round, back to step 6, next review = held date + 30 days), New focus (close, `cycle_close`, new cycle at step 1 with the same goal), Change goal "No" now carries open commitments too (SPEC 5.2) | `core/state_machine.py` `_keep_going`, `_new_focus`, `_close_and_start` | `test_cycle_end.py` (4) |
| Carry-over choice on step 1, "Still open from Cycle n": Bring it / Close it (reason) / Decide later; `GET /carryovers` | `_carryover_choice`, `api/views.carryovers`, `app/results/page.tsx` | `test_cycle_end.py` |
| Review records keep their `review_round`; the review page shows a new round as not confirmed | `_confirm_review`, `views.review` | `test_keep_going_starts_the_next_round_back_on_step_6` |
| Step 7: "What next?" at the top after Confirm review, each choice explained and confirmed once | `app/review/page.tsx` `WhatNext` | browser: New focus → cycle 2 step 1 → Bring it |
| Step 2 "Get ready" links to the optional steps 3 and 4 (ticked once done) | `app/kit/page.tsx` | browser |

Test: `cd backend && uv run pytest -q` → 337 passed; `cd frontend && npm run check` passes. Databases restored to the
user's state after the walk-through.

## Steps 3–4, print kit, step rules, timeline (2026-10-27)

User report after task 06: Print kit printed the whole screen; steps 3 and 4 were "Soon"; pages could be used out of
order before Commit and Review were done; the Decision history timeline was crowded; on step 5 the item of a
commitment could be picked before any focus item.

| change | where | test |
| --- | --- | --- |
| Print kit prints a kit document only (agenda, questions with sources, "For you, before", "Last time", team questions, guidance); without a kit the button says "Create the kit first" | `app/kit/page.tsx` `PrintKit`, `globals.css` print rules | browser |
| Steps 3 Invite the team and 4 Gather input, optional and simulated (SPEC 15.2; choices in OPEN_ITEMS #60): actions, views, `invite_message` and `form_themes` modes, the team's anonymous form page | `core/team_input.py`, `api/main.py`, `agents/plan_followup.py`, `agents/coach.py`, `app/invite`, `app/input`, `app/form` | `test_team_input.py` (6) |
| Step rules: locked steps, read-only steps, sidebar locks, "Leave without saving?" (#61) | `lib/flow.ts`, `components/flow.tsx`, Sidebar, TopBar, `ui.tsx` links, every step page | browser |
| Step 5: item select only after a focus item is ticked; only focus items offered; an AI item that is not a focus item says so | `app/meeting/page.tsx` | browser |
| Timeline: label column, one lane per decision and cycle with its own markers, last 30 months, current cycle labelled with its dates | `app/history/page.tsx` `Timeline` | browser |
| Tests can no longer reach Azure (#62) | `tests/conftest.py` | full suite runs in 6 s |

Browser walk-through on T006 (live model for the kit, the invitation and the themes; databases backed up first and
restored after): locked step 6 → kit → invitation drafted and sent → form opened, one answer from the team page, sample
answers, themes, two questions added to the kit → meeting confirmed → steps 2–5 read-only, form closed → timeline.
Found and fixed on the way: the browser's time picker showed Chinese (now a 24-hour list); date pickers allowed today;
duplicate questions broke React keys; the kit lost its "AI draft" label after team questions were added; the form
stayed open after the meeting record.

Test: `cd backend && uv run pytest -q` → 333 passed; `cd frontend && npm run check` passes.

## Agent handoffs merged: task 06 (2026-10-27)

Source: `agent_handoffs_workpack.zip` (RAG, Results Analysis, Conversation Coach, Plan & Follow-up, the shared step
5–7 files, and Jessie's reference chat). Task file: `spec/tasks/06_INTEGRATE_AGENT_HANDOFFS.md`. The package stayed
outside the repo. Shared files were merged three-way against the commit the teammate started from (2857af7), keeping
LF endings and our later work. Nothing was committed (the user commits).

| part | what changed | test |
| --- | --- | --- |
| 0 baseline | 225 passed; front-end check passes; map in `docs/CODEMAP.md` | — |
| 1 RAG | `rag/retriever.py`, `ingest.py`, `qa_service.py`, `README_RAG.md`; chat search uses `retrieve_evidence`; index built locally (19 passages from d01–d04, git-ignored) | `test_rag.py`, `test_rag_qa.py`, `test_chat_search_without_an_index_returns_no_passages` |
| 2 schemas, guard | `GuardContext.extra_checks`; `MeetingDraft` per SPEC 7.4 + patch (#52) | `test_guards.py` |
| 3 Results Analysis | contract inside the guard; passages, Decision History and app commitments from agent.db; our list-shaped RankingView kept | `test_results_analysis.py`; live: cards with passages and explanation |
| 4 Coach | `agents/coach.py` (v3 prompt), `dispatch.write_kit`, `GET /kit`, step 2 page bound to it (lengths from the API, kit parts, sources, "Last time", fallback note) | `test_coach.py`, `test_kit_and_notes_requirements`, `test_kit_route_offers_the_lengths_and_the_draft` |
| 5 Plan & Follow-up | agent, `tools/plan_check.py`, `evidence.py`, `reminders.py`, step 5–7 actions and views; `kpi_change` moved to `tools/stats.py`; track and review pages bound to the API in our design | `test_plan_followup.py`, `test_plan_tools.py`, `test_agent_handoffs.py`; void tests replaced: `test_11_plan_check` (member ids), `test_12_kpi_evidence_annual` (years) |
| 6 chat | already the reference stack; ported Gallup excerpts, `retrieve_evidence`, full-hostname endpoint check, the earlier-turn values test | table below |
| 7 front end | chat tables, sources with excerpts, step 2, 5, 6, 7 pages | `npm run check`; browser walk-through |
| 8 clean-up | `QA` and `ScreenAction` removed; folder READMEs; `docs/USER_GUIDE.md` (new) | `test_readmes.py` |

Part 6 checklist: C1 usage limit, C2 injection, C3 names, C4 history, C5 three tool calls, C6 three passages, C7 team
scope, C8 tool errors, C9 `calculate`, C10 rounding, C12 wording, C14 one rewrite, C15 hand-off button, C16 tables,
C18 model errors, C20 demo date, C21 `agent_calls`: **already met** (tests in `test_usage.py`, `test_orchestrator.py`,
`test_chat_tools.py`, `test_chat_output.py`, `test_chat_history.py`). C11 earlier-turn values: met, **test added**.
C13 SQL answer check: met (`orchestrator._sql_check`); the sandbox's own check is #48. C17 sources: **fixed** (excerpt,
`tools/chat_tools.py`, `agents/orchestrator.py`, `core/chat_service.py`). C19 endpoint: **fixed** (`config.endpoint_is_ours`,
both clients). C21 also **fixed**: chunk ids and the rejected rewrite are now logged on fixed replies. C22 column
mapping: met, OPEN_ITEMS #58.

Live walk-through on gw-sb-07 (T006, about 15 calls; databases backed up first): create the kit (45 min, model) →
organize notes → confirm the meeting → track → review → summary → confirm → Change goal "No" → cycle 2 with new
cards. Problems found and fixed, each with a test: Organize notes failed twice at `REASONING_EFFORT=medium` (output
cut off at 1600 tokens; now `low`, #4); the review summary called `next_value` "available" (prompt v2); a card
explanation contained an Armenian word (English-only check); a Gallup chat answer was refused because the passage ids
`[d02-p2-2]` read as numbers; two needless regenerations (kit citations in notes, commitment texts in the summary);
`NAMES_TO_CHECK` never shown; unsaved edits lost after a blocked button; Keep going / New focus led to "not available"
(now "Soon"). Details: OPEN_ITEMS #57.

Test: `cd backend && uv run pytest -q` → 327 passed; `cd frontend && npm run check` passes.

## Orchestrator + Results Analysis handoff merged (2026-10-26)

Source: the teammate's `orchestrator_results_analysis_handoff.zip` with its two Chinese manuals. Their 74 tests pass here
unchanged. The handoff replaces the chat built in task 04 (OPEN_ITEMS #47). Integration fixes and why: #48, #49.

| step | result |
| --- | --- |
| copy `agent_owned/`, add `RankingExplanation` / `Cards.explanation` to `agents/schemas.py` | 74 handoff tests pass |
| wire: `api/main.py` → `core/chat_service.py`; `core/dispatch.py` cards get Gallup passages and Decision History; `config.SQL_TOOL_PATH` → `tools/sql_tool.py`; front end draws chat tables | end-to-end API tests on this app's `agent.db` |
| remove duplicates: `core/router.py`, `guard/chat_check.py`, `tools/executor.py`, their tests; `langgraph` dependency; old chat code in `llm/client.py`; offline demo chat ported (`llm/fake_responses.OfflineDemoChat`) | full suite green |
| fixes found by the full suite: empty fallback cards (RankingView shape), chat crash without `agent.db`, endpoint hostname in code, `minimal` effort, two canaries, a test that would have called Azure | each has a test |
| live test on gw-sb-07 (about 10 calls) | first run: answers were raw JSON with `{{placeholders}}` (shared rules stub, #40) → fixed and blocked by the chat check; then correct: Q02 3.84 / 37th, Q10 3.72 / 83rd, Q07 3.19 → 3.08 → 2.77, refusal of an individual question, "Go to" for the kit, trend table; Step 1 cards and explanation from the model pass the guard on the first attempt |
| Step 1 shows the explanation (AI draft); chat tables hide columns that are the same on every row | browser |

Test: `cd backend && uv run pytest -q` → see the final count in the commit; `cd frontend && npm run check` passes.
Docs updated: README "Where is …?", AGENTS stack, ARCHITECTURE, CODEMAP, SPEC_CONFORMANCE, both diagrams.

## Task 04 after task 03 B1 (2026-10-22)

- Plan: B1 built `data/agent.db` with the SPEC 3.4 names and added the SPEC 3.1 columns to `app.db`, so the temporary
  bridges go.
- Changes: `tools/sandbox.py` reads only `config.AGENT_DB` (package mapping and `config.AGENT_DB_PACKAGE` deleted);
  `core/router.py` `_ensure_columns` deleted; chat turns store `chat_turns.screen`; the package-mapping test is now
  `test_built_agent_db_has_the_spec_tables` (runs on the built `data/agent.db`, skipped without it); OPEN_ITEMS #38, #43.
- Test: `cd backend && uv run pytest -q` → 209 passed; `cd frontend && npm run check` → passes.

## Task 04 chat assistant (2026-10-22)

Plan: replace the classify router and its `INTERIM` replies (OPEN_ITEMS #36) with the Orchestrator `chat` mode, in
small steps, tests after each: sandbox → tools → model client → output check → limits → flow → UI.
`data/agent.db` does not exist yet (task 03 B1 is building it), so the sandbox reads the data package's `agent.db`
under the SPEC 3.4 names (OPEN_ITEMS #35, #38).

| step | change (files) | tests |
| --- | --- | --- |
| sandbox | `backend/tools/sandbox.py`: per query, one team's rows of `agent.db` in memory, SPEC 3.4 tables without team_id, read-only; SELECT only, one statement, authorizer allows only sandbox tables/columns and a short function list, 100 rows, 1 s; years below MIN_N and their changes removed again; package schema mapped; `config.AGENT_DB`, `AGENT_DB_PACKAGE`, `RAG_K_CHAT` | `test_chat_sandbox.py` (22) |
| tools | `backend/tools/executor.py` rewritten: get_item, list_items, compare, get_levels_overall, get_kpis, get_commitments_history, calculate (only numbers from tool results, `Decimal`), sql_sandbox (one fix, then "Score record"), search_gallup_docs (3 passages; [] until P5), request_handoff (`available: false` + page); no team_id in any schema; listed names scrubbed from results. `tools/model_tools.py` keeps only the step-screen views; `core/team_members.replace_names` / `all_names` | `test_chat_tools.py`, `test_tools_more.py` test 13 rewritten for the new executor |
| model client | `llm/client.py`: `chat()` with function calling (`responses.create`, `tools`, `tool_choice` none after 3 calls), tokens; shared retry loop; `FakeLLM.chat_steps` | through the flow tests |
| output check | `guard/chat_check.py` (SPEC 9.4): numbers at displayed rounding (mean 2, percentile 0, percent 1 decimals), sign, manager's numbers, public rule numbers, calculate results; causes, individuals and listed names, other teams, profanity, canary, internals (tools, tables, snake_case, SQL), full Q12 text, Gallup statements need a passage. `guard/defaults.py` leak list now has the chat tool names | `test_chat_check.py` (29) |
| limits | `core/usage.py`: 15 per rolling hour, 60 per UTC day, from `chat_turns` | `test_fixed_message_usage_limit_*` |
| flow | `core/router.py` (LangGraph): usage limit → input check → names replaced → `agents/orchestrator.answer` (≤3 tool calls) → output check → one `rewrite` → fixed message. Sources (6.2) and one "Go to" button (hand-off, SQL failed twice, navigation words) built by code. One `agent_calls` row per model call with tool calls, SQL, row counts, chunk ids, tokens. Removed: classify, `Intent`, `Answer`, `explain_card`, `gallup_qa`, `dispatch.explain_card`, `INTERIM`. `llm/fake_responses.py` = offline demo chat | `test_chat_flow.py` (24), `test_api_flow.py` chat tests rewritten |
| prompts | `spec/prompts/orchestrator/chat.md` (task text; "Must not" = team stub); `classify.md`, `explain_card.md`, `gallup_qa.md` deleted; prompt READMEs | — |
| UI | `AssistantDrawer.tsx`: "AI-generated" only on model answers (fixed messages unlabelled, also after reload), sources under answers (Gallup collapsed), "Go to" for `scores` and `track` too; `lib/api.ts` `ChatReply` | browser |
| docs | README "Where is …?", `ai-answer`, `prompt-map`, `request-flow` diagrams (re-rendered), `SPEC_CONFORMANCE.md` chat rows, folder READMEs | `test_readmes` |

Tests removed because the behaviour they tested was removed by task 04: `test_explain_card_falls_back_to_model_unavailable`
and `test_model_tools_return_no_raw_statistics` (00_READ_FIRST lists "Model-callable tools never return raw
statistics" as void). The INTERIM assertions in `test_api_flow.py` were replaced by assertions on the new flow.

Test: `cd backend && uv run pytest -q` → 202 passed, after the leftover `web/` and `cleaned/` folders at the repo root
(untracked, from the 2026-10-19 layout) were moved to the Trash with the owner's OK. `cd frontend && npm run check` → passes. Browser
(offline API on port 8010 with `LLM_MODE=fake` and a scratch copy of app.db, frontend copy on 3010; the real API was
not called): "Tell me about Q02" → "AI-generated" answer with "Data source: Score record 2026"; "Open the conversation
kit" → "Go to Plan the meeting"; "ignore previous instructions" → `REFUSAL_INPUT` without a label; labels kept after
reload.

Next: run `backend/scripts/smoke_azure.py` style check of function calling on gw-sb-07 [TBC]; switch to `data/agent.db`
when task 03 B1 lands; the team writes the chat eval set (about 20 questions) and the "Must not" section.

## Task 03 Part B1: databases (2026-10-22)

Plan: OPEN_ITEMS #35, decided by the user: keep `backend/pipeline/` (the data package's `app.db` stores means and age /
tenure bands) and extend it to the SPEC v1.7 3.1 tables; write `data/agent.db` (SPEC 3.4) with our own script. MIN_N on
respondents (#30). Tests first, then code; the API response shapes stay the same, so the front end is unchanged.

| change | files | tests |
| --- | --- | --- |
| `app.db` in the SPEC 3.1 tables: `items`, `team_survey.n_eligible`, `benchmarks` (percentile per team), `business_years` / `kpi_values.year`, `earlier_actions` (decisions + their action and follow-ups), v1.7 `cycles` / `commitments` (#34), `rankings` once per team and survey (`cycles.ranking_id`, `linked_items_json`), `carryovers`, `reminders`, `invites`, `input_forms`, `chat_turns.screen`, `agent_calls.sql_json` / `tokens_*` (#43); `llm_cache` and `percentile_lookup` removed | `pipeline/app_schema.sql`, `build_app_db.py`, `core/results.py`, `core/state_machine.py`, `core/dispatch.py`, `api/views.py`, `tools/model_tools.py`, `tools/stats.py`, `core/router.py` (one query), `guard/defaults.py` (leak names) | `test_app_db_has_the_spec_3_1_tables`, `test_cycles_and_commitments_have_the_v1_7_shape`, SPEC 13 test 16 `test_16_synthetic_benchmark` |
| `data/agent.db`: six SPEC 3.4 tables with `team_id`, reportable years only (changes against a hidden year NULL), numbers from `core/results.py` unrounded, names replaced, owners as assigned yes / no, no counts / drafts / member list; temp file, mode 0444, swapped in. Built by `build_app_db.py` and again after a confirmed record (Change goal "No" at step 5, the only record written so far) | `pipeline/build_agent_db.py` | SPEC 13 test 17 `test_17_agent_db`, `test_agent_db_numbers_match_the_app`, `test_agent_db_is_read_only`, `test_agent_db_rebuilt_after_a_confirmed_record` |
| tests that named old tables | `conftest.py` (`app_db` also points `AGENT_DB` to a temp file), `test_privacy_and_secrets.py` (`items.text`), `test_state_machine.py` (new cycle has `ranking_id`) | — |
| docs | `pipeline/data_dictionary.md` (both databases), `pipeline/README.md`, `tests/README.md`, `spec/OPEN_ITEMS.md` #34, #35, #38, #43 and new #46, `docs/log/SPEC_CONFORMANCE.md`, `README.md` "Where is …?" | `test_readmes` |

Test: `cd backend && uv run pytest -q` → 209 passed. `cd frontend && npm run check` → passes. `uv run python
pipeline/build_app_db.py` rebuilt `data/app.db` and `data/agent.db` (demo reset): agent.db has 111 team-years (3 hidden),
1443 item rows; `tools/sandbox.py` reads it directly; Support Center - Evening 2026 = Q12 strength 83rd, Q07 23rd and Q02
37th opportunities, overall 3.93, 71st. Every API GET and every page answers 200; Decision History and Score record
render without console errors.

Not done in B1: `cycles.step` keeps the Demo 0 numbering 0–5 (SPEC 1–7), the meeting-draft schema and `plan_check`
still use `owner_name`, nothing writes `reminders` / `carryovers` / `chat_turns.screen` yet (action bodies, B5/B6).
An `app.db` built before B1 must be rebuilt (`uv run python pipeline/build_app_db.py`). Questions: OPEN_ITEMS #46.

## Task 03 Part A for SPEC v1.7 (2026-10-22)

New team documents: SPEC v1.7, `00_READ_FIRST.md`, task 03 (A1–A14), task 04, AGENTS.md, ui_reference, instructor
facts, and data package v3.5 (four new KPIs, `kpi_definitions.csv`).

| item | change (files) | tests |
| --- | --- | --- |
| docs | `spec/SPEC/*` = v1.7 verbatim by section (+ `15_demo1.md`); `spec/tasks/00_READ_FIRST.md`, `03`, `04`; tasks 01 and 02 deleted; `spec/ui_reference.md`; `docs/reference/PROFESSOR_MATERIALS.md`; AGENTS.md hard rules, GW, data and privacy taken over with this repo's paths | `test_privacy_and_secrets` also skips the verbatim SPEC (2.4 says the endpoint is not secret) |
| data v3.5 | `data/raw/` = package v3.5 (old v3.4 kept outside the repo); `backend/pipeline/` carries productivity, safety incidents, profitability (`gross_margin_rate`) and shrinkage; `config.KPIS` = 8 metrics; 2-decimal display for safety incidents | `test_data_build` |
| A1 | MIN_N on team size (`core/results.check_min_n`, benchmark set in `build_app_db.py`); `RESULTS_HIDDEN` v1.7; Score record "Results show for teams of 4 or more" | team of 3 hidden, team of 4 shown, team size not respondents; SPEC 13.2 tests 9–11 (test 10 xfail, OPEN_ITEMS #30) |
| A2 | "Ask" button; drawer titled "Ask" with `ASK_HEADER`; answers labelled "AI-generated"; navigation and screen requests only offer a "Go to" button; Interface Agent and its prompt removed | `test_chat_with_fake_llm`, `test_screen_request_in_chat_changes_nothing` |
| A3 | `core/messages.py` generated from SPEC 6.4 word for word; removed keys live as `INTERIM` replies in `core/router.py` until task 04; requirement strings v1.7 | `test_messages.py` (catalog = SPEC file) |
| A4 | `.txt` / `.pdf` only; `.docx` → `UPLOAD_DOCX_PENDING`; else `UPLOAD_UNSUPPORTED` | `test_notes_file.py` |
| A5 | `team_view_prefs(favorite_items_json, favorite_charts_json, saved_on)`, older tables migrated; `CONFIRM_*_FAVORITE` | `test_view_prefs.py` (+ `saved_on`) |
| A6 | "Assessment at the time"; `ORG_AVERAGE_NOTE` from the catalog; statuses Not started / In progress / Done | browser |
| A7 | goal selector: 8 metrics, ones without data disabled with `KPI_NOT_AVAILABLE`; Set / Change goal refuse them | `test_goal_selector_greys_metrics_without_data` |
| A8 | Step 2: strength always included; tick 1–2 opportunities (first by default); 20/30/45/60 | `test_kit_and_notes_requirements` |
| A9 | Step 5: `NOTES_AI_NOTE`; focus items picker (1–3); item column = focus items; owner select from `team_members` + "Edit team list" (`core/team_members.py`, `/api/teams/{id}/members`); "AI suggestion" Accept / Remove; missing owner or due date only warns | `test_confirm_meeting_with_a_missing_owner_is_not_blocked`, `test_team_members.py` |
| A10 | Step 6: `TRACK_NOTE`, `REMINDERS_NOTE`, the reminder templates as previews; no code sends email or invites (`notifications.NoOpSender`) | `test_notifications.py` |
| A11 | Dashboard "This cycle's items"; `NEXT_VALUE` from the back end | `test_next_value_names_the_next_survey` |
| A12 | Step 7: this cycle's items (focus marked after the meeting), `EMPTY_STEP_7`, "71.8 before · Next value: 2027 survey", Change goal, Adjust the plan "Soon"; Survey overview unchanged (built 2026-10-19/20) | browser |
| A13 | "Synthetic demo data" on every screen; bands ≥75 / 50–74 / <50 with number and label (unchanged) | browser |
| A14 | `/api/health` unchanged: llm, deployment, key_present, min_n | `test_min_n_comes_from_the_api` |

Test: `cd backend && uv run pytest -q` → 118 passed, 1 xfailed, 1 failed (`test_readmes`, only the leftover `web/` and
`cleaned/` folders on this computer). `cd frontend && npm run check` → passes. Click-through Dashboard → Steps 1, 2,
5, 6, 7 → Decision History, Survey overview, Score record: none of "Team's view", "Favourite", "Next annual update",
the 5 threshold or "Ask the assistant"; "Synthetic demo data" on every page.

**Decision 2026-10-22 (after the click-through):** the team chose MIN_N on respondents, not team size (OPEN_ITEMS #30).
`check_min_n` and the benchmark set count respondents again; T020, T032 and T035 (2026) are hidden; SPEC 13.2 test 10
passes without xfail. Tests: 118 passed, 1 failed (`test_readmes`, leftover folders only).

Not done in Part A: the database shapes for focus items, owners and commitment statuses (Part B1, OPEN_ITEMS #34);
the chat assistant (task 04); moving the key out of `.env` (the owner does it, #31). Questions: OPEN_ITEMS #29–37.

## Task 03 Part A (2026-10-19) — align the web app with the handbook

Plan: put SPEC v1.5, task 03 and the AGENTS.md rule changes into the repo; write `docs/CODEMAP.md` with the baseline;
then A1–A10. Part B (real back end) is the next phase, one pull request per step.

| item | change (files) | tests |
| --- | --- | --- |
| docs | `spec/SPEC/*` = SPEC v1.5 verbatim, split by section; `spec/tasks/03_ALIGN_WITH_HANDBOOK.md`; AGENTS.md (four agents, org-average comparison only in "Why chosen", gpt-5.4, MIN_N 4, task 03 current); `docs/CODEMAP.md` | — |
| A1 MIN_N 4 | `config.py`; `core/messages.py` (`RESULTS_HIDDEN`, requirement strings); benchmark teams by `MIN_N` in `pipeline/build_app_db.py`; `/api/messages` sends `min_n`, the UI reads it (`frontend/lib/team.tsx`, Score record) | `test_7_min_n_three_respondents_are_hidden`, `test_7_min_n_four_respondents_are_shown`, `test_min_n_comes_from_the_api`; `test_data_build` (3 team-years below 4) |
| A2 screen requests | `SCREEN_REQUEST_UNSUPPORTED` v1.5 text; offline classifier checks screen words first; `spec/prompts/orchestrator/classify.md` v2 examples; the chat drawer never moves the screen (`navigate` → a "Go to" button) | `test_screen_request_in_chat_changes_nothing` |
| A3 fixed messages | checked word for word: `WHY_REDIRECT` (+ button to Step 2), `NOT_IN_DOCS`, `MODEL_UNAVAILABLE`, Ask panel header | existing chat tests |
| A4 notes upload | `core/notes_file.py` (.txt, .docx via the standard library, .pdf via pypdf; 2 MB); `POST /api/teams/{id}/notes/extract` (JSON, base64; saves nothing); Step 5 upload uses it | `test_notes_file.py` |
| A5 Favourite in DB | `team_view_prefs` (v1.5 columns) in `pipeline/app_schema.sql`; `core/view_prefs.py` (upgrades an older app.db); `GET/PUT/DELETE /api/teams/{id}/view`; Survey overview reads it per team, Save / Reset ask first | `test_view_prefs.py` (incl. SPEC 13 test 15) |
| A6 history note | "These are the original records from the time. The organization average is for reference only." | browser |
| A7 card fallback | each Step 1 card shows `CARD_FALLBACK` exactly, or the model text labelled "AI draft" | `test_set_goal_writes_ranking_and_fallback_cards` |
| A8 reminders | previews only; no code path sends anything; `notifications/` with `NoOpSender` | `test_notifications.py` |
| A9 labels | coloured percentile bands with number and word (`BandPill`); "Synthetic Benchmark" next to percentiles; "Synthetic demo data" on every screen | browser |
| A10 health | `/api/health`: `llm`, `deployment`, `key_present`, `min_n` (no key, no hostname) | `test_min_n_comes_from_the_api` |

Test: `cd backend && uv run pytest -q` → 100 passed, 1 failed (`test_readmes`, only because the old `web/` and
`cleaned/` folders are still on this computer). `cd frontend && npm run check` → passes. Click-through Home → Steps
1, 2, 5, 6, 7 → Decision History: no "Juniper", no 5-respondent threshold text. Support Center - Evening 2026: strength
Q12, opportunities Q07 and Q02, overall 3.93 (+0.11), 71st.

Not done in Part A: everything in Part B. New questions: `spec/OPEN_ITEMS.md` #19–25.

## Gate status (2026-10-14)

| phase | gate | status |
| --- | --- | --- |
| P0 Recon | layout, deps, `config.py`, `.gitignore`, `.env.example`, `docs/PLAN.md` | ✅ |
| P1 Data | cleaned layer v1.0 + `app.db`; counts, n = participation, cleaning log 731, dim/fact/agg counts, agent DB, no row-level table, 8 sub-threshold team-years | ✅ `test_counts_and_privacy`, `test_cleaning.py` |
| P2 Calculations | SPEC 13 tests 1–6, 11, 16; `kpi_evidence` annual; percentile lookup | ✅ |
| P3 Workflow | state machine, records, messages; SPEC 13 tests 7, 8, 9 | 🟡 engine, all requirement checks, messages, Set goal, test 7 and test 8 (disallowed steps) done; action bodies and test 9 open |
| P4 LLM & guards | client, prompt loader, FakeLLM, guards, executor; tests 10, 13 (executor), 14 | ✅ |
| P5 Agents | Demo 0 modes; each: valid accepted, bad → retry → fallback, logged | 🟡 classify, card_rationales, explain_card done; generate_kit, gallup_qa, extract_notes, review_summary and RAG open |
| P6 Screens | all screens; `scripts/demo_walkthrough.py` steps 0→5 | 🟡 screens laid out, Results/Overview/Score record/History live; walkthrough needs P3/P5 |
| P7 Live check | smoke `ok`; each built mode passes the guard once live | 🟡 smoke ok; classify, card_rationales, explain_card live-tested |
| P8 Docs | README, HOW_TO_USE, SUMMARY, RESPONSIBLE_AI, OPEN_ITEMS | 🟡 README, OPEN_ITEMS, PLAN, ARCHITECTURE, SPEC_CONFORMANCE done |

## Iterations

### 2026-10-14 · P0–P2 skeleton
- Plan: uv project, SPEC 12 layout, data build, calculation tools with SPEC 13 tests.
- Changes: `data/build_app_db.py`, `tools/stats|ranking|levels|plan_check.py`, `core/results.py`.
- Test: `uv run pytest -q` → green. Build log matches README (15/15/21/19/8 fixes, 8 team-years below n = 5).
- Next: workflow and LLM.

### 2026-10-14 · P4 + first agents, web UI
- Changes: `llm/client.py` (Responses API, FakeLLM), `guard/`, LangGraph chat flow, FastAPI, Next.js screens.
- Live: smoke failed with `minimal` reasoning effort (rejected by `gpt-5.4`) → `medium`; smoke `ok`.
- Prompt fixes after live runs: ranks vs statistics in `card_rationales`; no "down −0.18", no nested parentheses.

### 2026-10-14 · SPEC conformance pass
- Plan: put SPEC and the team's AGENTS.md in the repo; check every section; fix deviations.
- Fixed: agents read/wrote the DB (rule 3) → `core/dispatch.py`, `core/agent_runner.py`, `core/router.py`;
  wrong-step checks now evaluate every SPEC 5.2 requirement in 5.3.8 order; chat shows "Go to {screen}" buttons
  instead of auto-navigating (6.1); empty-state texts word for word from 6.3 via `GET /api/messages`; Set goal never
  hidden; tie note and Decline badge back on Results; "Demo mode: all teams"; forward-only demo date (2.3);
  Decision History link in the header (6.2); `tools/executor.py` (rule 4, test 13); `tools/evidence.py` (test 12);
  `tools/agenda.py` (test 16); `tools/history.py` (3.3); `data/data_dictionary.md`; client timeout 30 s and
  content-filter on `incomplete_details`; endpoint host removed from AGENTS.md; CI workflow.
- Test: `uv run pytest -q` → 72 passed.
- Next: P3 action bodies (Organize notes → Confirm meeting → Confirm review → Keep going / New focus) with
  `core/records.py` and SPEC 13 test 9; then P5 Coach + Plan & Follow-up modes and RAG.

### 2026-10-14 · Bug hunt (ponytail-audit) and simplification
- Found by using the app: Set goal showed "Couldn't reach the app server". Cause: `database is locked`. Set goal held
  a write transaction while the model wrote the cards (5–7 s); page loads that also write timed out.
- Fixed: autocommit connections, WAL set once at build, 30 s busy timeout; Set goal writes goal + ranking + step in one
  short transaction and calls the model after the commit (`core/db.transaction`).
- Fixed: parallel first page loads created several active cycles for one team (T001 had 4). Unique index
  `one_active_cycle_per_team` + `INSERT OR IGNORE`.
- Fixed: a double click on Set goal could write two goals. Step re-checked inside the transaction; buttons show a
  spinner and ignore clicks while their action runs (never greyed out).
- Fixed: every server error showed "Couldn't reach the app server"; 500s now say the server had a problem.
- Fixed: Next.js proxy timed out at 30 s, shorter than a model call plus one guard retry → 120 s.
- Fixed: rebuilding the DB could replay an old WAL file → build removes `app.db-wal` / `app.db-shm`.
- Lean: removed `llm/cache.py`, `rag/ingest.py`, `confirm_record`/`edit_record` stubs, `/api/demo/reset`, unused
  config constants, the step-change column nobody read, the meeting page's copy of the server's is_manager rule;
  card_rationales and explain_card prompts shortened (v4), still guard-clean on the first try live.
- Test: `uv run pytest -q` → 75 passed (new: `tests/test_concurrency.py`). Browser: double click, chat (explain, out
  of scope, injection, Gallup question), kit, meeting, team below MIN_N, demo date. Parallel burst through the proxy:
  all 200, one goal, one active cycle, no server errors.

### 2026-10-14 · Team documents: cleaned layer v1.0, ui_reference v2, build manual
- Plan: add the three documents; build the cleaned-layer pipeline the doc specifies; restyle the UI to ui_reference v2;
  record everything in `docs/CHANGELOG.md`.
- Changes: `cleaning/` (01–05, checks, run_all); `data/build_app_db.py` builds from the cleaned layer (app.db
  byte-identical to before); web UI rebuilt to v2 (step headers, bottom bar, folds, drawer, verb sidebar, mobile nav);
  key-name fallback; first review date default on the server.
- Test: `uv run pytest -q` → 85 passed. Browser at 1440 and 375 px.
- Next: P3 action bodies and SPEC 13 test 9; P5 Coach and Plan & Follow-up with RAG.

### 2026-10-19 · Workspace layout
- Plan: group the repo into `backend/`, `frontend/`, `data/`, `docs/`; a README in every folder; AGENTS.md rule that
  every new file is added to its folder's README; map old paths for SPEC, task files and received docs.
- Changes: see `docs/log/CHANGELOG.md` (2026-10-19 · Workspace layout). Paths come from `backend/config.py` only.
- Test: `cd backend && uv run pytest -q` → 91 passed (new: `tests/test_readmes.py`); `pipeline/build_app_db.py`, `pipeline/run_all.py` and
  `pipeline/01_clean.py` run from `backend/`; `cd frontend && npx tsc --noEmit && npm run lint && npm run build` clean;
  both servers start from `.claude/launch.json` and `/results` loads data with no console errors.
- Next: teammates move their local `Dataset/` and PDFs once (README "Moving from the old layout").

### 2026-10-19 · Team workflow view
- Plan: teammates see and edit only documents and prompts; agents do tests and code; diagrams make things easy to find.
- Changes: `team.code-workspace`, README "Team workflow", `docs/tasks/TEMPLATE.md`, `backend/prompts/README.md`
  (where each prompt runs), Mermaid in `docs/README.md` and `docs/ARCHITECTURE.md`, `frontend` `check` script,
  VS Code "Check before release", CI frontend job, AGENTS.md "Team workflow".
- Test: `cd backend && uv run pytest -q` → 91 passed; `cd frontend && npm run check` passes, also without the
  generated `next-env.d.ts` and `.next/` (as in CI); all six Mermaid diagrams render with mermaid 11 (checked in a
  browser), no syntax errors.

### 2026-10-19 · WORKFLOW.md, English only, drawn diagrams
- Plan: one place for the actual work; no Chinese in the repo; nicer diagrams (team chose beautiful-mermaid, style A).
- Changes: `WORKFLOW.md`; English `cleaned_layer_v1.0.md` and `build_manual.md`; `SETUP_zh.md` removed;
  `docs/diagrams/` (6 `.mmd` + `.svg`), `frontend/scripts/render-diagrams.mjs`, `npm run diagrams[:check]`, CI step.
- Test: `cd backend && uv run pytest -q` → 91 passed; `cd frontend && npm run check` and `npm run diagrams:check` pass;
  every SVG checked by eye in Chrome; no Chinese characters in any tracked file.

### 2026-10-19 · spec/ folder
- Plan: put everything teammates edit in one folder instead of hiding the rest with a VS Code workspace.
- Changes: `spec/` (spec, UI rules, designs, data design, open items, prompts, word lists, tasks) with its README;
  `team.code-workspace` removed; config paths, READMEs, AGENTS.md, WORKFLOW.md and two diagrams updated.
- Test: `cd backend && uv run pytest -q` → 91 passed; `npm run check` and `npm run diagrams:check` pass.

### 2026-10-19 · SPEC split, "Where is …?"
- Plan: smaller SPEC files without changing the spec; one clear answer to "where is the RAG / SQL / system prompt?".
- Changes: `spec/SPEC/` (11 files + index), README "Where is …?" with `ai-answer` diagram, links from WORKFLOW.md and
  `spec/README.md`, references updated, AGENTS.md rules for both.
- Test: split verified line for line against the original; `cd backend && uv run pytest -q` → 91 passed;
  `npm run check` and `npm run diagrams:check` pass.

### 2026-10-19 · spec/ in plain English
- Plan: make `spec/` readable for non-programmers without changing any requirement.
- Changes: humanizer skill installed; 14 files rewritten (six parallel agents); AGENTS.md writing rule.
- Test: a checker compared each file with its committed version (code spans, numbers, headings, list numbers,
  protected message and Q12 rows): all OK. Spot-checked the ranking, goal view and test 12 wording against the
  original. `cd backend && uv run pytest -q` → 91 passed.
