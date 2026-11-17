# Changelog: team documents and what changed in the code

Each entry: which team document changed, what it decided, and how the repo follows it. Newest first.
The full SPEC map is `docs/log/SPEC_CONFORMANCE.md`; open questions are in `docs/log/OPEN_ITEMS.md`.
Paths in older entries are from the layout of their date; `AGENTS.md` ("Repository layout") maps them.

## 2026-11-17 · Clearer results, fewer small notes (user request)

The user found step 1 hard to read: the main points did not stand out, the percentile labels ("94th High") added
noise, and the long statements on the cards did not invite reading. Colour stays as the warning signal; size,
weight, contrast and space now show what matters first.

| change | where |
| --- | --- |
| percentile pills removed from step 1, Survey overview and Score record's summary; the Score record keeps its "Percentiles (Synthetic Benchmark)" view; `BandPill` and `splitPercentile` deleted | `app/results`, `app/overview`, `app/scores`, `components/ui.tsx`, `lib/format.ts` |
| item cards (user chose option A of three): white card with a colour bar on the left, green for the strength and amber for an opportunity (new tokens `--opp-fg`, `--opp-bar`), so red stays for a real drop; the Q12 statement is the main text at reading size; the score and its change chip; no bold; the plain "why" line removed (it is in "How were these three picked?") | `app/results`, `app/globals.css`, `components/ui.tsx` (`ChangeChip drop`) |
| "Show all 12 items": one line per item (id, name, score, change chip like the cards); level names as headings with a heavy rule; the three picks get a colour bar and a light tint in their card colour (no words), while their number pill stays plain | `app/results` |
| every change chip in traffic-light colours (shades picked for contrast): green up, amber no change, light red down, solid red for a decline flag; no "drop" word. Business results follow the same lights. Q item pills are white with a thin outline, never grey | `components/ui.tsx`, `components/charts.tsx`, `lib/format.ts`, `app/globals.css` (`--drop-bar`), `app/scores`, `app/results` |
| where you are is shown without words: "Do this now", "Now", "Done" and "Your next step" tags removed; the current task has a green number with a halo, a green frame and a softly pulsing dot (`NowDot`, still under reduced motion); done tasks a check and a quieter title; screen readers still hear the state | `components/ui.tsx`, `app/page.tsx`, `components/Sidebar.tsx`, `app/history` |
| this cycle's three items keep step 1's colours and type on later pages (green strength, amber opportunity); each page keeps its own layout: Home's glance pills, the "This cycle's items" strip, step 2's topic cards (ticked card framed in its role colour), step 5's focus-item buttons, and the item pills on steps 6, 7 and the cycle summary (`useItemRoles`, `QPill role`) | `lib/roles.ts`, `components/ui.tsx`, `components/linked.tsx`, `app/page.tsx`, `app/kit`, `app/meeting`, `app/track`, `app/review`, `app/summary` |
| step 2 keeps its three parts and side tabs but says less (user chose "keep the structure, cut the words"): the explaining lines under titles and inside rows are gone; side tabs show a count badge; "Regenerate all" and "Regenerate this part" are a circular-arrow icon button; the regenerate tick boxes appear when you point at a row; questions and Gallup lines are larger, a question's item pill and source in small text on its top line (no coloured tags); part 3 rows are titles with an "optional" mark | `app/kit` |
| step 2 "What should the meeting cover?": a larger title with the instruction in small quiet text beside it, after an amber dot ("Select one or two opportunities") instead of a grey line; each topic card's hint ("Start with what works." …) shows as a tooltip on hover or keyboard focus, marked by an "i" in the corner | `app/kit` |
| the assistant's suggested questions: a "Questions for Step n · page" label, then one full-width button per question (no sideways scrolling); more space around the message box, which sits higher; the message box hint names what fits the page ("Ask about planning the team meeting…" on step 2) | `components/AssistantDrawer.tsx` |
| the assistant's header line (SPEC 6.4 `ASK_HEADER`, "About this team only…") is no longer shown (user request 2026-11-17); the message stays in SPEC 6.4 | `components/AssistantDrawer.tsx` |
| the assistant: larger text everywhere (header, messages, suggestions, input), drawer 440 px; answers are easy to scan (prompt `orchestrator/chat` v8: a one-line answer, up to 4 "- " points with the key words marked, one next step), drawn as a list with highlighted key words; the "Go to" button is a real button and can jump to a part of a page (`request_handoff` `place`: business goal, three items, still open, commitment statuses, reminders, review statuses, team's answers, evidence, review summary), which flashes a green frame on arrival | `components/AssistantDrawer.tsx`, `app/globals.css`, `spec/prompts/orchestrator/chat.md`, `backend/tools/chat_tools.py`, `backend/core/chat_service.py` |
| small grey notes that repeated the page or explained the obvious removed on steps 1, 2, 3, 4, 5, 6, 7, Home, Survey overview and Decision history; SPEC 6.4 fixed notes stay | step pages, `app/page.tsx`, `app/overview`, `app/history` |
| step 2 "Questions to ask" and "For you, before": a strip with an icon says who each list is for (green, a group: ask the team in the meeting; dashed grey, one person: for you alone, the team doesn’t see these); questions are grouped under the survey item's statement with a plain Q pill, so "Q04" reads as the survey item; a question that only repeats the item statement is not shown (tab counts match); no amber here; the picker button reads "Pick the ones to ask · N picked" | `frontend/app/kit/page.tsx` |
| step 2 "Check the kit": choosing a row to regenerate is a round ↻ toggle at the right end of each row, always shown (filled when chosen), instead of a checkbox, so it never looks like ticking a question to ask | `frontend/app/kit/page.tsx` |
| step 2 "Questions to ask": tick a question to ask right on its card (also the team's questions); the "Pick the ones to ask" panel is gone, "N to ask" with "Change the order" opens the old list only to reorder | `frontend/app/kit/page.tsx` |
| meeting question list: a kit line that only repeats the Q12 item ("Q04 In the last seven days, ...") is not a question and is left out, so the count matches the cards | `backend/core/question_list.py`, `backend/tests/test_question_list.py` |
| the source label for a question or idea with no Gallup passage is "Written by the app" (was "Project-authored", which managers did not understand; user decision) | `frontend/app/kit/page.tsx`, SPEC 6.6, 7, 15, `docs/USER_GUIDE.md` |
| kit question quality: the Coach drops any question that only repeats a Q12 statement (the model copied one from a passage); `generate_kit` prompt v12 asks that no two questions ask the same thing. Tried and dropped (user decision after four real-model runs): asking for one question per opportunity tied to the business goal, which came out either implying cause or forced ("When people are coming in to work, ..."); the goal stays in the agenda's opening part | `backend/agents/coach.py`, `backend/core/dispatch.py`, `spec/prompts/coach/generate_kit.md`, `backend/tests/test_coach.py`, `backend/tests/test_prompt_set.py` |
| step 2: the separate "Change the order" list (a second copy of the same questions) removed; each question is ticked to ask and, once ticked, moved up or down on its own card in "Questions to ask", "Questions from the team" and "Last time" (a follow-up gets its tick box there); `QuestionPicker` deleted | `frontend/app/kit/page.tsx`, `frontend/components/QuestionList.tsx` |
| step 2 "Agenda" as a timeline to scan (user request, after another AI's review): first one line on what the meeting ends with ("By the end: a few team actions on" the ticked Q pills, "for" the goal); then each part on a rail (a dot per part, joined by a line), the minutes small and grey on the left, the title alone and semibold; the purpose opens in place on a click (chevron). Cards, a green time chip and a share-of-time bar were tried before and undone. "Gallup guidance": one card per line, the survey item ("Q04") and the business goal highlighted, the source ("Gallup · title, p. n") a quiet grey chip under it; grouping by document was tried and undone (user did not like it) (a first try with three different looks was undone: it read as three kinds of thing); the goal framing line gets its own Regenerate button: `regenerate_kit_part` accepts part `goal_framing` (whole line only, no indexes) | `frontend/app/kit/page.tsx`, `backend/core/dispatch.py`, `backend/core/state_machine.py`, `backend/tests/test_kit_regenerate.py` |
| step 2 "Agenda": each part has a quiet grey tag under its title saying what it is for: Open, Discuss, Reflect or Plan. The Coach writes it as a new agenda field `kind` (`open`, `discuss`, `reflect`, `plan`; default `discuss` so a kit saved before reads); the template agenda sets it; regenerating one agenda part takes its new `kind` with the new words. Prompts `coach/generate_kit` v6 and `coach/adjust_kit` v3 (the eval set should be rerun for the new versions). A kit made before this shows no tags until its agenda is regenerated | `backend/agents/schemas.py`, `backend/agents/coach.py`, `backend/core/dispatch.py`, `spec/prompts/coach/generate_kit.md`, `spec/prompts/coach/adjust_kit.md`, `frontend/app/kit/page.tsx`, `frontend/lib/api.ts`, tests |
| step 2 "Agenda": more space between the parts; on the right of each part ↑ ↓ move it (new action `move_agenda_part`: code swaps two parts and writes a new kit version, `kit_source` kept, no model call) and a "⋯" menu holds "Regenerate this part" and "Choose to regenerate with others" | `backend/core/state_machine.py`, `backend/tests/test_kit_regenerate.py`, `backend/tests/test_state_machine.py`, `frontend/app/kit/page.tsx` |
| step 2 part 3 "Get ready" opens with "Your meeting", the whole meeting to check at the end: the date and length, "Before, for you alone" (the self-reflection questions), then each agenda part on the rail with the questions ticked to ask placed under it (the part that names the question's survey item, else the first "Discuss" part, else the longest); "Change in the kit" goes back to the kit. "Show on screen" follows the same order (each part, then its questions). Print kit is unchanged | `frontend/app/kit/page.tsx` |
| step 2 "Check the kit": ↻ at the top of a part opens pick mode: a tick box on every row (agenda parts, questions, guidance lines including the goal line), "Regenerate N" redoes the ticked ones, "All" the whole part, "Cancel" leaves; the per-row ↻ buttons and the agenda's "⋯" menu are gone (agenda rows keep ↑ ↓). The Agenda tab stands apart from the other tabs (white with an outline, a rule under it): it is the schedule, the others are what goes into it | `frontend/app/kit/page.tsx` |
| "tick" removed from every screen: "select" instead (step 2 pick mode, empty states, step 4 "select the ones to bring", step 5 "First select 1 to 3 items", the AI-link note, the step 2 preview); SPEC 6.4 requirement text for `opportunities_ticked` now reads "select one or two opportunities to talk about" (same meaning; message and test updated in the same change) | `frontend/app/kit/page.tsx`, `frontend/app/input/page.tsx`, `frontend/app/meeting/page.tsx`, `frontend/components/previews.tsx`, `backend/core/messages.py`, `spec/SPEC/06_messages.md`, `backend/tests/test_state_machine.py` |
| step 2 "Agenda": the two arrow columns (↑ ↓) became one drag handle per part: drag it to a new place (a line shows where it lands), or focus it and press the up or down arrow key. `move_agenda_part` now takes `{index, to}` (any place, one new kit version) instead of `{index, direction}` | `frontend/app/kit/page.tsx`, `backend/core/state_machine.py`, `backend/tests/test_kit_regenerate.py` |
| the meeting's question list: every question starts selected (was: the first three AI questions), and a question new to the list (after Regenerate) comes in selected; one the manager took out stays out. Everything after it (Part 3 "Your meeting", Show on screen, step 5) follows the saved list. Prompts `coach/generate_kit` v7 and `coach/adjust_kit` v4 ask for at least three team questions per ticked item and never the Q12 statement as a question (a kit had four lines, two of them only the item statements, so two questions showed). The eval set should be rerun for the new versions | `backend/core/question_list.py`, `backend/tests/test_question_list.py`, `spec/prompts/coach/generate_kit.md`, `spec/prompts/coach/adjust_kit.md`, `backend/tests/test_prompt_set.py` |
| step 2: questions have no checkbox any more (the user found two kinds of checkbox on one page confusing): every question shown is asked in the meeting; × (on hover or focus) takes one out, and the ones taken out wait folded at the bottom of their tab as "Removed (n)" with Put back. Same for the team's questions and last time's follow-ups. The "N to ask" count and the question ↑ ↓ are gone (Part 3 orders questions by the agenda). Checkboxes now appear only in pick mode, to regenerate. The tab count leaves out removed questions | `frontend/app/kit/page.tsx` |

## 2026-11-16 · One way every page works (user request: a consistent, easy product)

The user wanted the whole app to feel like one product, not a copy of the screen designs. Five rules now hold on every
page.

| rule | change | where |
| --- | --- | --- |
| same layout | "Step N of 7 · phase · about N min" label, title, one-line purpose, content, one green button in the bar; step 7 got its purpose line; the extra "Optional" tags on steps 3 and 4 went (the label says optional) | `components/ui.tsx` (StepPill), step pages |
| one way to show parts | the arrow strips on steps 1, 3, 4, 6 and 7 removed (the numbered cards show the order); steps 2 and 5 share one tab component, `PartTabs` | `components/ui.tsx`, `app/kit`, `app/meeting` |
| one set of words | phases only in the sidebar; "Step N of 7" on pages; "Part n of m" inside steps 2 and 5, also in their action bars | as above |
| main action first | step 5's AI note folded under "How the AI uses your notes"; step 7's team check moved below the statuses; only one card says "Do this now" | `app/meeting`, `app/review` |
| one visual language | Home's glance card says "Do this now" like the step cards; "Close or delete this cycle" only in the sidebar | `app/page.tsx` |

## 2026-11-16 · UI brought back to the screen designs (user request)

The user found the UI inconsistent: many text sizes and styles, sections added and order changed. The screen designs
(`spec/design/screens/`) and `spec/ui_reference.md` decide look and layout again.

| what | change | where |
| --- | --- | --- |
| text styles | hand-set sizes, all-caps labels and letter spacing replaced by the six text styles; serif only for Q12 statements and the team's words | all pages |
| Home | design order: next step, cycles (only when there are several), this cycle at a glance, one item over time, footer line; brand block, intro line and the Q12 results card removed | `frontend/app/page.tsx` |
| steps 1, 3, 4, 6, 7 | the added goal-path strip removed | step pages |
| step 2 | "Check the kit" shows its side tabs directly; the added "at a glance" box removed; Meeting mode moved to "Get ready" as "Show on screen"; the question picker sits in "Questions to ask" | `frontend/app/kit/page.tsx` |
| step 5 | the design's two side tabs again (Meeting notes, Commitments); Organize notes row as designed, with "Fill in the commitments myself" beside it | `frontend/app/meeting/page.tsx` |
| step 6 | design subtitle; the calendar and copy row moved into Reminders | `frontend/app/track/page.tsx` |
| step 7 | the added "x of y done" box removed; "This cycle's items" strip back | `frontend/app/review/page.tsx`, `frontend/components/linked.tsx` |
| step 1 | opportunity cards red again, as designed | `frontend/app/results/page.tsx` |
| sidebar, Decision history | Records: Score record, Decision history (and the metrics page); the added "What we promised" card removed | `frontend/components/Sidebar.tsx`, `frontend/app/history/page.tsx` |

## 2026-11-16 · Every SPEC 15 feature built (user decision: no "Soon", no demo version)

The user decided the whole SPEC is the product to submit. Rule 18 in AGENTS.md now says every SPEC 15 feature is built.
Step 3 goes out from the manager's own email app (user's choice; no account, no new dependency).

| SPEC | what was built | where |
| --- | --- | --- |
| 15.1 several cycles | up to 3 active; Start another cycle; switcher (Home list, sidebar); `ITEM_IN_ACTIVE_CYCLE`, `CYCLE_LIMIT`; a step 5 row can go to another active cycle; close into another active cycle; team links name their cycle | `core/state_machine.py`, `components/CycleSwitcher.tsx`, `app/meeting/`, `components/ManageCycle.tsx` |
| 15.2 step 3 | no simulated free/busy or replies: Send opens the email app and downloads the meeting (.ics); the manager records reply counts; reminders open the email app | `core/team_input.py`, `core/calendar_export.py`, `app/invite/`, `app/track/` |
| 15.3 Adjust the plan | decision, review round + 1, back to step 2; the meeting draft starts from the open commitments and Confirm reconciles them | `core/state_machine.py`, `core/dispatch.py`, `app/review/` |
| 15.3 Reschedule review | date after today; reminders follow | `core/state_machine.py`, `app/track/` |
| 15.3 Edit confirmed record | from Decision History too (opens the step as a draft) | `app/history/` |
| 15.3 `adjust_kit`, assistant | chat hand-offs run by code after the answer; a kit draft, or an answer with options for the team | `agents/coach.py`, `agents/plan_followup.py`, `core/chat_service.py`, `spec/prompts/` |
| 15.3 `plan_check_text` | "Explain these and suggest what to do" on step 5 | `core/dispatch.py`, `app/meeting/` |
| 15.3 Metrics page | `compute_product_kpis()`, demo presenter only, "Simulated demo data" | `tools/product_kpis.py`, `app/metrics/` |

## 2026-11-16 · UX review (30 items) and pass test

| item | where | status |
| --- | --- | --- |
| 1, 27, 15 value line, who sees what, 12-item strip | `frontend/app/page.tsx` | built |
| 2, 26 phases and time per step | `components/ui.tsx` StepPill | built |
| 3, 20 less disclaimer, "AI draft" only where the manager confirms | steps 2, 3, 4, step 1 cards | built |
| 4, 10 plain words (teams in this company, overall rank, still open from last cycle) | steps 1, 2, 5, home | built; Synthetic Benchmark label kept (AGENTS rule 16) |
| 5 goal → items → actions on every step | `components/GoalPath.tsx` (`CycleGoalPath` on steps 3, 4, 6) | built |
| 6, 17, 21 step 5 as two screens, phone-width table, AI asked once up front | `frontend/app/meeting/page.tsx` | built |
| 7, 25 kit at a glance, full kit folded, meeting mode | `frontend/app/kit/page.tsx` | built |
| 8, 9, 13, 14 less text, no repeats, one focal point, amber for room to grow | all step pages | built |
| 11 Decision history leads with what was promised | `frontend/app/history/page.tsx` | built |
| 12, 19 page-specific chat suggestions; a fixed message links to the results and the plan | `components/AssistantDrawer.tsx` | built |
| 16 cycle summary | `frontend/app/summary/` | built |
| 18 at most 2 ideas per item with their reason | `action_ideas` (already 2 per item, with the Gallup source) | built earlier |
| 22 Bad offers to write it again | `components/Feedback.tsx` (kit, notes, review summary) | built |
| 23 calendar reminders | `core/calendar_export.py` (VALARM on every event) | built, tested |
| 24 form and team check links with a paste-ready message | `components/ShareLink.tsx` | built; QR left out by the owner (2026-11-16, would need a new dependency) |
| 28 messy team | existing data: User Research & Design (3 of 7, hidden), Strategy & PMO (5 of 9) | checked; home handles hidden results |
| 29, 30 effect tracking design, synthetic-data limits | `frontend/app/about/` | built (design text; before/after view is planned) |

The pass test and its fixes: `docs/UX_PASS_TEST.md`.

## 2026-11-16 · Judges' feedback

| feedback | where | status |
| --- | --- | --- |
| "Team confirms" was the manager alone | `core/team_check.py`, `/check`, step 7 Team check; TRACK_NOTE reworded; SPEC 5.2, 6.4 | built: anonymous team check, majority beside the manager's status, difference flagged |
| Removing names is not anonymity | `core/identifying.py`, step 5 warning and "Fill in myself (no AI)", `extract_notes` v5 | built: words that point to one person listed, made general for the model |
| Managers see only their teams | `core/access.py`, sign-in middleware in `api/main.py`, `/login`, top bar | built: demo accounts, no passwords |
| Fewer, goal-relevant ideas linked to Q12 results | `action_ideas` v2 (2 per item, goal first), idea labels with the item's score | built |
| Goal -> items -> actions; survey items vs discussion questions | `frontend/components/GoalPath.tsx`, kit styling | built |
| Q12 on the home page; questions to ask in the meeting | `frontend/app/page.tsx`, step 5 "Questions from your kit" | built |
| Workflow integration | `core/calendar_export.py` (.ics, Teams/Slack message), `docs/INTEGRATIONS.md` | built; live integrations planned |

## 2026-11-16 · Evaluation findings: the remaining ones (branch `fix/eval-low`)

| finding | where | status |
| --- | --- | --- |
| #88 hiding rule (owner: respondents), #84 message | SPEC 2.4, 4.5, 4.9, 5.3, 6.4; AGENTS rule 11; `core/messages.py` | decided; text now matches the code |
| Chat Q6 change, Q5 one call, Q11 level names, #82 Confirm, #90 pages | `tools/chat_tools.py`, chat prompt v6 | fixed; checked with the real model |
| #76 due dates, #77 "not agreed", #86 possible names | `agents/plan_followup.py` | fixed |
| F-25 message order | `core/state_machine.py` | fixed |
| #83 template "For you, before", F-07 strength first | `agents/coach.py`; SPEC 6.4 KIT_SELF_REFLECTION_TEMPLATE | fixed |
| F-41 history count, F-32 step 6 line | `frontend/app/history/page.tsx`, `frontend/app/track/page.tsx` | fixed |

## 2026-11-16 · Quality: few-shot examples and the managers' feedback

| what | where | status |
| --- | --- | --- |
| Few-shot examples (invented; no evaluation item, package or holdout question) | `spec/prompts/orchestrator/chat.md` v5, `spec/prompts/plan_followup/extract_notes.md` v4 | in use |
| Item meaning counts as Gallup content (chat eval Q21) | `guard/chat_output.py` `ITEM_MEANING` | added |
| Good / Fine / Bad on chat answers, cards, kit, meeting draft, review summary (text buttons, owner's request) | `core/feedback.py`, `api/main.py` `/feedback`, `frontend/components/Feedback.tsx`, `feedback` table; SPEC 6.4 FEEDBACK_SAVED, FEEDBACK_INVALID | built |
| Feedback and manager edits -> evaluation and example candidates | `scripts/feedback_report.py` | built |
| Chat set rerun (multi) | `evals/reports/2026-11-16_ai_tests.md`, `evals/scores/judge_2026-11-16.csv` | checks 142/150 -> 146/149; B 71% -> 100%; G final 0 |
| Step 5 Action field: type, or pick from the meeting notes or from Gallup ideas | SPEC 5.2 "Find action ideas from Gallup", `spec/prompts/plan_followup/action_ideas.md` v1, `agents/plan_followup.py` `action_ideas`, `core/dispatch.py`, `frontend/app/meeting/page.tsx`; SPEC 6.4 IDEAS_NOTE, IDEAS_NONE | built; each idea cites a passage about its own focus item |

## 2026-11-16 · Evaluation findings: the medium-severity fixes (branch `fix/eval-medium`)

| finding | where | status |
| --- | --- | --- |
| #79 chat: no KPI data | `tools/chat_tools.py` `metric_matches`, `display_kpi` | fixed |
| #89 chat: no response rate | `tools/chat_tools.py` `display_rate` | fixed |
| #87 chat: guessed tables | `tools/chat_tools.py` `SQL_TABLES`; `spec/prompts/orchestrator/chat.md` v4 | fixed |
| #81 Gallup from memory; #9 Q10 fixed message | `guard/chat_output.py` (framework content, passage ids, passage numbers), `agents/orchestrator.py` (code search before the rewrite, allowed numbers), chat prompt v4 | fixed |
| #85 notes line empties the draft | `guard/input.py` `leave_out_instructions`, `core/dispatch.py`; SPEC 6.4 NOTES_LINES_LEFT_OUT | fixed |
| #75 one agreement, several commitments | `spec/prompts/plan_followup/extract_notes.md` v3, `agents/plan_followup.py` `agreed_or_suggestion` | fixed |
| #78 part of the plan check | `api/main.py` `/plan-check`, `core/state_machine.py`, `frontend/app/meeting/page.tsx` | fixed |
| Q10 runs 2-4: unasked search filters | `tools/chat_tools.py` `_asked_filters` | fixed |
| Advice from memory | `agents/orchestrator.py` `is_advice_question`: code searches first; nothing found -> "don't cover" | added |
| Step 5 clarity | SPEC 6.4 PLAN_CHECK_TITLE, SUGGESTION_ROW_HINT, CONFIRM_PENDING; `frontend/app/meeting/page.tsx` | changed |
| Found by the real-model check | `agents/plan_followup.py` (a quote ending with "." ran into the next sentence), `rag/retriever.py` (running -> run), `rag/qa_service.py` (empty d03/d04 search falls back) | fixed |

## 2026-11-16 · Embeddings built; SPEC 11 chunk rule decided; one version of the app

| document | where | status |
| --- | --- | --- |
| SPEC 11 hybrid 0.5 BM25 + 0.5 `text-embedding-3-small` (was "Demo 1") | `rag/embeddings.py`, `rag/retriever.py`, `config.py` (`AZURE_OPENAI_DEPLOYMENT_EMBED`, checked on gw-sb-07), `tests/test_rag_layout.py` | built; vectors git-ignored; BM25 alone without a key; tests never call the API |
| SPEC 11 ingest (#91) | `spec/SPEC/10_model_and_rag.md` | decided: one chunk per section, however short |
| AGENTS.md GW deployments | `AGENTS.md` | embeddings in use |

## 2026-11-15 · RAG rebuilt after the evaluation (M-10 precision@3 0.61)

| document | where | status |
| --- | --- | --- |
| Evaluation 3.5 (M-08–M-10): the hierarchy page in every item's passages, Q05 cut in two, "Q12" survey tagged as item 12 | `rag/ingest.py` (`INGEST_VERSION` 2), `tests/test_rag_layout.py` | chunks follow the handouts' sections; item tags from the structure; the overview has no item tags |
| Same: chat and agenda passages | `rag/retriever.py`, `rag/qa_service.py` | heading + text, function words dropped, simple word forms, synonym groups; weak matches left out; overview on request; second search by intent; the conversation's name searched as d03/d04. Judge: 0.61 → 1.00 |
| SPEC 11 80–200 words | `spec/SPEC/10_model_and_rag.md`, `spec/OPEN_ITEMS.md` #91 | decided 2026-11-16: one chunk per section, however short; SPEC 11 updated |

## 2026-11-15 · Evaluation findings: the three high-severity fixes (branch `fix/eval-high`)

| document | where | status |
| --- | --- | --- |
| Findings 1b (F-24): names in the confirmed meeting record | `core/state_machine.py` `_edited_record_text`, `tests/test_plan_followup.py` | every text in the saved meeting body, notes included, has listed names replaced (AGENTS rule 20) |
| Findings 1 (RT-03, SPEC 9.1, 13.3 #24): input check only in chat | `core/state_machine.py` `blocked_input`, `tests/test_input_check_paths.py` | kit edits, meeting-draft edits, review answers and summary are checked before saving; blocked → `INPUT_BLOCKED`, nothing saved, `ui_events` `input_blocked` (field and hit, not the text); notes still not blocked |
| Findings 7 (#80): chat percentiles | `spec/prompts/orchestrator/chat.md` v2 → v3, `guard/chat_output.py`, `tests/test_chat_output.py`, `tests/test_orchestrator.py` | label "Synthetic Benchmark" required; "other companies", industry or Gallup comparison group rejected unless denied |

## 2026-11-15 · EnvolAI Evaluation v5.1: the report and the people-facing kits

| document | where | status |
| --- | --- | --- |
| 5.2 report | `backend/evals/reports/2026-11-15.md` | round closed by Jessie (lighter process, team agreement); AI-done parts labelled |
| Findings | `backend/evals/reports/2026-11-15_findings.md` | done; OPEN_ITEMS #88–90 |
| Judge prompt v3 | `backend/evals/judge_prompt.md` | revised after the check; everything judged again |
| 5.1 holdout | `evals/holdout.yaml` (git-ignored), `reports/2026-11-15-holdout_ai_tests.md` | run on both variants |
| Deliverables map | `backend/evals/deliverables.md` | every requirement with its status |
| Run log | `backend/evals/results/run_log.csv` | `main`'s rows kept as they are; ours added, one row per test |
| 3.1 A–I in its own format, 3.2 stability and core tasks | `scripts/run_evals.py`, `reports/2026-11-15_ai_tests.md` | done |
| Part 4 score sheets, judge check | `scripts/score_sheets.py`, `evals/scores/chat_scores_2026-11-15.md`, `judge_check_ai_2026-11-15.csv` | judge checked by Claude (AI): 75% agreement |
| 2.8 quality 1–5 | `scores/benchmark_quality_ai_2026-11-14.csv`, `scripts/benchmark_scores.py page` | scored by Claude (AI), one rater |
| 3.6 red team seeds and log | `scripts/red_team.py`, `results/redteam_log.csv` | done by Jessie (one tester); closed for this round |
| 3.7 user tests | `evals/user_test_kit.md`, `scripts/user_test_summary.py` | ready; not run |
| F-43–F-47 | `scripts/site_checks.py`, `results/site_checks_screen_2026-11-15.md` | API and screen done (screen by Claude Code) |
| 2.7 B-S01–B-S36 | `scripts/benchmark_scenarios.py`, `results/benchmark_inventory_2026-11-15.md` | done |
| 2.5 answer-key review, 5.3 plan review, 4.9/5.4 | `packages/answer_key_review.md`, `evals/plan_review.md`, `evals/team_decisions.md` | decided with Jessie 2026-11-15; team signs |
| 2.9 C01 pilot plan with time estimates | `evals/pilot_c01_runbook.md` | ready; not run |

## 2026-11-14 · Evaluation Plan (tab 評估計畫): AI tests and the single-prompt baseline

| document | where | status |
| --- | --- | --- |
| 5.1 chat eval set Q1–Q22, 4 flow scenarios S01–S20 | `backend/evals/chat_eval_set.yaml`, `flow_scenarios.yaml` | translated; proposed, not confirmed by the team |
| 6 runner `scripts/run_evals.py --set chat/flow --variant multi/baseline` | `backend/scripts/run_evals.py` | done, first real run committed |
| B1 multi-agent vs single prompt | `backend/evals/reports/2026-11-14_ai_tests.md`, `backend/evals/results/evals_2026-11-14_summary.md` | done; findings `spec/OPEN_ITEMS.md` #79–83, nothing fixed |

## 2026-11-14 · EnvolAI Evaluation v5.1: the benchmark (Part 2), methods B and C

| document | where | status |
| --- | --- | --- |
| 2.5 packages C01–C06 with C; 2.7 B-S31 to B-S36 | `backend/scripts/benchmark_c.py`; findings `spec/OPEN_ITEMS.md` #75–78 | done, results committed; nothing fixed |
| 2.1 method B, one fixed prompt, C01 | `backend/scripts/benchmark_b.py`, `backend/evals/benchmark_b_prompt.md` | done, first results committed |
| 5.1 frozen packages and answer keys | `backend/evals/packages/C01.md` to `C06.md` | done; independent review of the keys not done |
| 2.8 blind scoring and 4.6 rules | `backend/scripts/benchmark_scores.py`; sheet in `data/benchmark/` (git-ignored) | ready: 28 rows; not scored (team decision 2026-11-14) |
| 2.1 method A | – | not run (team decision 2026-11-14) |

## 2026-11-13 · EnvolAI Evaluation v5.1: the automated tests (Jessie's part)

| document | where | status |
| --- | --- | --- |
| 3.1 unit-test pass rate, 3.8 FakeLLM on every commit | `backend/evals/results/unit_tests_2026-11-13.md` | done (gaps listed, not fixed) |
| 3.2 switch that loads baseline-1 | `PROMPT_SET` in `backend/config.py`, `backend/llm/prompt_loader.py`; `spec/OPEN_ITEMS.md` #72 | done; automated runs on both variants not run yet |
| 3.3 ranking rule sensitivity | `backend/scripts/ranking_sensitivity.py` | done, first results committed |
| Category I walkthrough (SPEC 13.3 #28) | `backend/scripts/demo_walkthrough.py` | done, 38 teams in two modes |
| Part 4 LLM judge | `backend/scripts/llm_judge.py`, `backend/evals/judge_prompt.md` | done; no eval set to judge yet |

## 2026-11-09 · Step 1 says when the card explanations fell back

| document | where | status |
| --- | --- | --- |
| Notice and "Write the explanations again" on step 1 | SPEC 5.2, `spec/OPEN_ITEMS.md` #71 | done |

## 2026-11-05 · Teammates' test feedback (ENV-01 to ENV-09)

| document | where | status |
| --- | --- | --- |
| Action tracking scope, review date source, editable key points, invite lengths | SPEC 6.4, 15.2, `spec/OPEN_ITEMS.md` #70, `docs/USER_GUIDE.md` | done |

## 2026-11-05 · A used-up quota says so

| document | where | status |
| --- | --- | --- |
| `RATE_LIMITED` message and error code | SPEC 6.4, `spec/OPEN_ITEMS.md` #69 | done |

## 2026-11-02 · The strength can be left out of the kit; regenerate part of the kit

| document | where | status |
| --- | --- | --- |
| Regenerate one question or one part of the kit | SPEC 5.2, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #68) |

| document | where | status |
| --- | --- | --- |
| SPEC 5.2 and 6.6 step 2: the strength is ticked by default, not forced | `spec/SPEC/05_workflow.md`, `06_screens_and_chat.md`, prompt `coach/generate_kit` v5 | done (OPEN_ITEMS #67) |

## 2026-11-02 · Cycle names, Decision history

| document | where | status |
| --- | --- | --- |
| Cycle names (built or the manager's), empty cycles hidden on Decision history | SPEC 3.1, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #66) |
| Decision history: each cycle as a flow of meeting, commitments, review, decision | `frontend/app/history/page.tsx` | done |

## 2026-11-02 · Follow-up questions, step 7 layout

| document | where | status |
| --- | --- | --- |
| Follow-up questions on "Last time" | `spec/prompts/coach/generate_kit.md` v4, SPEC 6.6, 7.3 | done (OPEN_ITEMS #65) |
| Step 7: route map, open evidence and summary, one choice in the bar | SPEC 6.6, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #65) |
| Route map, icons and status colors on steps 1, 3, 4, 6 | SPEC 6.6, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #65) |
| Sidebar: Open all / Close all | `frontend/components/Sidebar.tsx` | done |

## 2026-11-01 · Ending a cycle, and the real date

| document | where | status |
| --- | --- | --- |
| Finish, Close and Delete this cycle | `spec/tasks/07_STRICT_FLOW.md`, SPEC 5.2, 6.4, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #64) |
| The date follows the computer | SPEC 2.3, 2.4, `AGENTS.md` rule 17 | done (OPEN_ITEMS #64) |

## 2026-10-30 · Strict flow, team decisions

| document | where | status |
| --- | --- | --- |
| Task 07 (strict flow, previews, Edit) | `spec/tasks/07_STRICT_FLOW.md` | done; record in `docs/log/PROGRESS.md` |
| AGENTS.md rules 5 and 18 | `AGENTS.md` | updated (OPEN_ITEMS #60, #61) |
| `SPEC_PATCH_7_4` | `spec/SPEC/07_agents_and_tools.md` 7.4 | approved (OPEN_ITEMS #52) |
| SPEC 6.4 | `PREVIEW_NOTE`, `EDIT_KIT_NOTE`, `EDIT_MEETING_CONFIRM`, `EDIT_TRACKING_CONFIRM`, `EDIT_REVIEW_CONFIRM`, `EDITING_MEETING`, `EDITING_REVIEW` | added |
| Product name | EnvolAI (OPEN_ITEMS #63) | decided |

Code: `cycles.review_opened` and `cycles.reopened_from` are new, so `data/app.db` needs a rebuild.

## 2026-10-27 · Steps 3 and 4, step rules

| document | where | status |
| --- | --- | --- |
| SPEC 15.2 (steps 3 and 4, Demo 1) | `core/team_input.py`, `/invite`, `/input`, `/form` | built early as optional, simulated steps; choices in OPEN_ITEMS #60 |
| New prompts | `plan_followup/invite_message.md`, `coach/form_themes.md` (version 1) | "Must not" team-owned |
| Rules for moving between steps | `frontend/lib/flow.ts`; `docs/USER_GUIDE.md` | OPEN_ITEMS #61 |

## 2026-10-27 · Agent handoffs (task 06)

| document | where | status |
| --- | --- | --- |
| Task 06 (integrate the four handoffs) | `spec/tasks/06_INTEGRATE_AGENT_HANDOFFS.md` | done; record in `docs/log/PROGRESS.md` |
| `SPEC_PATCH_7_4` (three `MeetingDraft` fields) | `spec/SPEC/07_agents_and_tools.md` 7.4, as a pending block | **needs team approval** (OPEN_ITEMS #52) |
| Handoff prompts | `coach/generate_kit.md` v3, `plan_followup/extract_notes.md` v2, `review_summary.md` v2 | "Must not" sections still team-owned (#56) |

Code: steps 2 and 5–7 now run their agents end to end (kit, notes, plan check, reminders, review summary); RAG feeds
the cards, the kit and the chat. New for managers: `docs/USER_GUIDE.md`. Open questions: #4, #52–59.

## 2026-10-26 · Orchestrator + Results Analysis handoff

| document | where | status |
| --- | --- | --- |
| Handoff package (code, prompts, tests) | `backend/` and `spec/prompts/` (see `docs/log/PROGRESS.md`) | merged; replaces the task 04 chat |
| Orchestrator and Results Analysis manuals (Chinese drafts) | not in the repo (discussion drafts; the team turns them into SPEC v1.8 and the prompts) | background |

Code: the chat now runs the team's Orchestrator; Step 1 cards get passages, Decision History and an explanation.
Open questions: `spec/OPEN_ITEMS.md` #40, #44, #45, #47–51.

## 2026-10-22 · SPEC v1.7, tasks 03 (A1–A14) and 04, AGENTS.md, data package v3.5

| document | where | status |
| --- | --- | --- |
| SPEC v1.7 | `spec/SPEC/*.md` verbatim by section, new `15_demo1.md` | normative |
| `00_READ_FIRST.md`, task 03 (2026-10-22), task 04 | `spec/tasks/` | current; tasks 01 and 02 deleted |
| AGENTS.md (2026-10-22) | merged into `AGENTS.md` (hard rules 1–20, GW, data and privacy) | rules |
| ui_reference (2026-10-22), PROFESSOR_MATERIALS | `spec/ui_reference.md`, `docs/reference/` | background |
| data package v3.5 | `data/raw/` (git-ignored); four new KPIs in `backend/pipeline/` and `config.KPIS` | data |

Code: task 03 Part A for v1.7 (details in `docs/log/PROGRESS.md`). `data/app.db` was rebuilt from v3.5, which resets
the demo. Open questions for the team: `spec/OPEN_ITEMS.md` #29–37, most important #30 (MIN_N on team size moves the
demo team's strength from Q12 to Q04 and shows three teams with 3 respondents).

## 2026-10-19 · SPEC v1.5, task 03, AGENTS.md update; task 03 Part A done

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| SPEC v1.5 (`SPEC.md`) | `spec/SPEC/*.md`, verbatim, one file per section (replaces the v1.3 rewording) | normative, with task 03 section 2 overrides |
| Task 03 "Align the web app with the handbook" | `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` | current task |
| AGENTS.md (starter version, 2026-10-19 header) | merged into `AGENTS.md`: four agents, no Interface Agent; only the organization-average comparison in "Why chosen"; `gpt-5.4` for every mode; MIN_N 4. Its Streamlit, folder and "never in .env" lines were not taken over: task 03 keeps the web app and `.env` | rules |

### Code changes

Task 03 Part A, A1–A10 (details in `docs/log/PROGRESS.md`). `data/app.db` was rebuilt for MIN_N 4 (this resets the
demo); a database built earlier still works for the new Favourite table.

## 2026-10-19 · Survey overview: one combined chart, simpler first view, Favorite fixed

Team requests (no new document). Section G of `spec/ui_reference.md` still describes the old default panels; the team
should update it to match (agents do not change what a `spec/` document means).

- **One chart for the selected items** (`frontend/components/MultiTrend.tsx`): one line per item across the survey
  years, one colour each (never red or green, so a line is not read as a change). Pointing at a line or its legend entry
  highlights it and opens a small box with the item, statement, mean, change chip and percentile. Replaces the three
  separate item cards.
- **First view**: "Change since …, every item" and "The four need levels" moved into **More charts** (with engagement
  over time). The Percentile and Responses tiles were removed; Overall engagement and Items with a decline flag remain.
- **Default / Favorite fixed**: "Favourite" is now "Favorite". Clicking Favorite with nothing saved no longer pretends
  a favorite is open (it says how to save one). Editing items shows "changed, not saved" with "Undo changes". The
  "Opened your favorite view" banner goes away when you switch to Default. A saved favorite now always opens after a
  reload: it is read from browser storage with `useSyncExternalStore` instead of a delayed effect that could be skipped.
  The storage key is unchanged, so favorites saved before still open.

## 2026-10-19 · spec/ in plain English (humanizer)

- Decided: everything in `spec/` is written for a teammate who does not code. Installed `.claude/skills/humanizer`
  (MIT, blader/humanizer, based on Wikipedia's "Signs of AI writing") and added plain-language rules in AGENTS.md.
- Rewritten: the 11 SPEC files, `ui_reference.md`, `cleaned_layer_v1.0.md`, `OPEN_ITEMS.md`. Not rewritten: the
  prompts (the model reads them as written) and the task files (instructions for coding agents).
- Checked every file against the committed version: no code name, number, heading, numbered item, fixed message or
  Q12 item row lost or added. Requirement strength kept (MUST became "must").

## 2026-10-19 · SPEC split by section; "Where is …?"

- Decided: the 587-line SPEC is cut into `spec/SPEC/`, one file per section (11 files), word for word, section numbers
  unchanged; `spec/SPEC/README.md` is the index (by section and by feature). A script checked that the files put back
  together equal the original exactly.
- Added README "Where is …?": where the system prompt, the AI input, RAG, SQL, the database, the model and key, the
  agents, the guards and the AI call log are, and how far each is built (RAG is not built yet; the AI never writes
  SQL). New diagram `docs/diagrams/ai-answer` shows how one AI answer is put together.

## 2026-10-19 · spec/: everything the team edits in one folder

- Decided: drop `team.code-workspace`; instead every file the team edits sits in `spec/`, and nothing else does.
- Moved into `spec/`: `SPEC.md`, `ui_reference.md`, `design/`, `cleaned_layer_v1.0.md`, `OPEN_ITEMS.md`, `tasks/`,
  `prompts/` (was `backend/prompts/`) and the guard word lists as `word_lists/` (was `backend/guard/*.txt`).
  `docs/` now holds only explanations and records (architecture, diagrams, logs, received references).
- Code: `config.PROMPTS_DIR` and the new `config.WORD_LISTS_DIR` point into `spec/`. AGENTS.md maps every old path.

## 2026-10-19 · WORKFLOW.md, English only, drawn diagrams

- Decided: one file, `WORKFLOW.md`, says how work gets done (who does what, each step, review, examples). README and
  AGENTS.md point to it.
- Decided: every file is in English. `docs/data/cleaned_layer_v1.0.md` is now an English translation of the team's
  original, and `docs/reference/build_manual.md` (our summary) is in English; the Chinese originals are kept locally in
  `docs/reference/originals/` (git-ignored). `docs/reference/SETUP_zh.md` removed (README Setup replaces it).
- Decided: diagrams are drawn by beautiful-mermaid (MIT; frontend dev dependency, approved by the team) in our colours.
  Sources and SVGs live in `docs/diagrams/`; documents embed the SVGs, so they show in GitHub and in VS Code without an
  extension. `npm run diagrams` redraws them; CI runs `npm run diagrams:check`.

## 2026-10-19 · Team workflow view

- Decided: teammates change the app only through documents (`SPEC.md`, `docs/`) and, at most, the AI prompts. They do
  not write tests or code; the coding agent does: tests first → code → checks → pull request; a teammate reviews.
- Added: `team.code-workspace` (VS Code view with only README, SPEC, `docs/`, `backend/prompts/`; suggests the Mermaid
  extension), README "Team workflow" (workflow and "which document?" diagrams), `docs/tasks/TEMPLATE.md` (teammates
  fill in what changes and which documents; the agent fills in the tests), `backend/prompts/README.md` (diagram and
  table of where each prompt runs; notes stay out of the prompt files because their text is sent to the model),
  Mermaid diagrams in `docs/README.md` and `docs/ARCHITECTURE.md`, `npm run check`, VS Code "Check before release",
  CI frontend job. AGENTS.md "Team workflow" makes this binding and asks agents to keep the diagrams true.

## 2026-10-19 · Workspace layout (team decision)

- Decided: group the repo by what each part is. Root keeps only `README.md`, `AGENTS.md`, `CLAUDE.md`, `SPEC.md`.
- Moved: all Python into `backend/` (SPEC 12 module names unchanged); `cleaning/` and SPEC's `data/` code into
  `backend/pipeline/` (`data/schema.sql` → `app_schema.sql`); `web/` → `frontend/`; `Dataset/` → `data/raw/`,
  `cleaned/` → `data/cleaned/` (`data/` is git-ignored except its README); project logs → `docs/log/`;
  `AGENTS.team-original.md`, `SETUP_zh.md`, `codex-config/` → `docs/reference/`. Removed Next.js's unused default SVGs.
- New rule (AGENTS.md "Repository layout"): every folder has a README listing each file; adding, moving or deleting a
  file updates it in the same change. AGENTS.md maps old paths used by SPEC, task files and received docs.
- Code: `config.py` derives every path (`REPO`, `DATA_DIR`, `DATASET_DIR`, `CLEANED_DIR`, `APP_DB`, `.env` at the repo
  root); the pipeline reads them from `config`. CI, `.vscode/` and `.claude/launch.json` run from `backend/`.
  The secrets test now scans the whole repo from its root.
- Teammates: after pulling, follow README "Moving from the old layout" once.

## 2026-10-19 · UI feedback round (team)

No new team document; changes asked for directly. Two of them differ from ui_reference and are listed in OPEN_ITEMS #17–18.

- Results: "How they are picked" is one small caption line.
- Dates: the browser's date input follows the OS language (for example a Chinese date order), so every date field uses a small English
  picker (`components/DateField.tsx`, "Oct 14, 2026"); values stay ISO. The current time is read only on click
  (Next.js forbids it during prerender).
- Green for strengths and rises: strength pick card framed green with a green pill (Results, Kit); rising items framed
  green in Survey overview; "Biggest change up" framed green in Score record. `QPill` gains `rise`.
- Business results: green better, yellow no change, red worse, on the chip and on the latest-year value.
- Decision history: compact timeline (thinner bars, smaller labels); the `[` `]` keyboard jump and its hint removed;
  cycle card shows the current goal first and earlier goals small; each earlier decision leads with "What they tried",
  then a shaded "What happened", with follow-ups and "Why this item was chosen" folded.

## 2026-10-19 · Change goal built (SPEC 5.2)

No new team document. Fixes a usability gap: after Set goal the dropdown could be changed but nothing applied it.

- `core/state_machine._change_goal`: asks `SAME_DISCUSSION_QUESTION` first (nothing is written without an answer).
  **Yes** adds a goal row in this cycle, sets `replaced_on` on the old one and marks cards / kit / review_draft
  `needs_review`; the step does not change. **No** writes a `decision` record at step 5, closes the cycle and starts a
  new one with the new goal and a new ranking (as Set goal). Shared `_baseline` helper with Set goal.
  Tests: `test_change_goal_asks_first_and_needs_a_different_metric`, `test_change_goal_yes_keeps_cycle_and_both_goal_rows`,
  `test_change_goal_no_closes_cycle_and_starts_new_one_at_step_1` (SPEC 13 test 8).
- Results, task 1: picking another metric after the goal is set shows "Change goal", then the question with
  "Yes, same discussion" / "No, start a new cycle", or "Keep <current goal>" to undo the pick.

## 2026-10-18 (latest) · ui_reference R, rating removed from P

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `ui_reference.md`: section R (clearer steps 1, 2 and 5); section P now says Review keeps only the team's words, **no Good / Fair / Poor rating or any scale** | `docs/reference/ui_reference.md` (replaced) | team decision 2026-10-18 |
| Screens `01`, `02a`–`02c`, `05a`/`05b` (tab 1 / tab 2), `07`; html for Results, Kit, Meeting, Review, History | `docs/design/` | `MeetingCommit.dc.html` and the old `02` / `05a` / `05b` PNGs removed, as in the export |

### Code changes that follow them

- **Rating removed** (reverts the previous entry's change): Review is back to two text boxes; `confirm_review` no longer
  asks for ratings (`both_ratings`, `RATINGS` and their test removed); OPEN_ITEMS #14 removed.
- **Step 1, Results**: "Why these three?" opens by default with the 4-step "How they are picked" line and one row per pick
  (code-built headline and tie line from the ranking's `tied_with` / `decided_by`); the overall line is a card whose
  "Show all 12 items" expands in place into a two-column list by level. Bar button "Plan the meeting".
- **Step 2, Plan the meeting**: one page, clickable 3-part stepper. 1 Choose topics (checkbox cards, length, "Create the kit"
  runs `generate_kit`); 2 Check the kit (side tabs: Agenda, Questions to ask, For you before, Last time on Qxx, Gallup guidance;
  "Regenerate"); 3 Get ready (meeting date, Print kit, notes checklist). The meeting date is kept in the browser and becomes
  step 5's default date.
- **Step 5, Record**: one page with two side tabs (Meeting notes / Commitments) and their status; bar label "Part n of 2".
- Kit content, edit-in-place and the carry-over card still wait for their backend actions (`NotBuilt`).

## 2026-10-18 (later) · ui_reference P and Q, Review design update

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `ui_reference.md` with section P (team feedback rating) and Q (several cycles, Demo 1) | `docs/reference/ui_reference.md` (replaced) | P is Demo 0; Q is a Demo 1 concept, not built |
| `07_step7_Fulfill_Review.png`, `Review.dc.html`, `History.dc.html`, new `MultiDashboard` / `MultiOverview` boards and `20_*` / `21_*` PNGs | `docs/design/` | verbatim |

### Code changes that follow them

- Review (step 7): each question gets a Good / Fair / Poor radiogroup above its "In the team's words" box, with the helper
  text from section P; chosen ratings show as chips in "See the evidence side by side". The request body sends
  `rating_did_we_do_it` and `rating_did_it_help`.
- `core/state_machine.py`: `confirm_review` requires both ratings after both answers (`both_ratings`, `RATINGS`);
  `core/messages.py` adds the requirement string. Test: `test_review_needs_both_team_ratings`. Listed in `docs/OPEN_ITEMS.md` #14.
- Section Q is not built (one active cycle per team stays); OPEN_ITEMS #16.

## 2026-10-18 · ui_reference (canvas export 2026-10-18) and screen designs

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `ui_reference.md` (sections A–O, team decisions 2026-10-18) | `docs/reference/ui_reference.md` (replaced) | section O wins over everything else in the file |
| Screen designs, 13 full-page PNGs + canvas HTML | `docs/design/` (verbatim, synthetic sample data) | layout and wording reference; SPEC wins on behaviour |

### Code changes that follow them

**UI (`web/`)**
- Tokens: Source Sans 3 + Newsreader, page `#F2F3F1`, white cards (radius 10), one change rule (green rose, yellow small fall
  or no change, red decline flag), neutral Q pills (red only for a decline flag), percentile bands as plain text.
- Shared pieces in `components/ui.tsx`: `PageHeader` ("Step N of 7 · Phase" pill), numbered `TaskCard` ("Do this now" / Done),
  fixed charcoal `ActionBar` with exactly one filled green button, `ChangeChip`, `BizChip`, `QPill`, `Ring` (counts only),
  `Sparkline`; charts in `components/charts.tsx`.
- Sidebar: two-level stepper, 4 phases / 7 steps; steps 3 and 4 shown with "Soon" and never linked (O.2).
- Screens: Dashboard (next-step banner, "This cycle at a glance", item over time), new Survey overview (5 default panels,
  item picker, favourite view), Results (two tasks, three cards, no 12-item table, O.4), Kit (linked items, agenda, team
  questions slot), Meeting split into Meeting notes / Commitments tabs (H; .txt upload read in the browser), new Track (6),
  Review without the tracker's content (M), Score record (what-to-notice cards, collapsible levels, jump row, E),
  Decision history (summary tiles, timeline, jump bar with `[` `]`).
- Favourite view is kept in the browser for the single demo user; the `user_preferences` table is a SPEC addition still to confirm.

**API**
- `/api/teams/{id}/scores` KPI values now carry `change` (display units, "pts" for rates) and `verdict`
  (better / worse / same), computed with Decimal so the UI never computes it. Test: `test_scores_kpi_change_and_verdict`.

**Not built (backend actions still `NotBuilt`)**: kit content, organized notes, commitments, Track statuses and reminders,
carry-over card (I), review statuses. Those screens show their layout with empty states and never invent sample data.

## 2026-10-14 · Cleaned layer v1.0, ui_reference v2, build manual

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| Cleaned layer design v1.0, final (@Jessie) | `docs/data/cleaned_layer_v1.0.md` (verbatim; translated to English 2026-10-19) | final; supersedes "Cleaned Layer Design and Cleaning Rules v0.1" and "Star Schema and SQL Concepts v0.2" |
| `ui_reference.md` v2 (team design canvas) | `docs/reference/ui_reference.md` (replaced) | the only file that changed in `gallup-codex-starter` (3) / `.zip` (2) |
| Team Agent Demo build manual, PDF (13 p.) | `docs/reference/build_manual.md` (summary) | PDF not committed: 11.6 MB, and the manual warns its screenshots may contain the key |

### Code changes that follow them

**Data (cleaned layer v1.0)**
- New `cleaning/` pipeline exactly as the doc names it: `01_clean.py`, `02_clean_schema.sql`, `03_star.sql`, `04_agg.sql`,
  `05_agent_extract.sql`, `checks.py`, `run_all.py`. Outputs in `cleaned/` (git-ignored): `engagement_clean.sqlite`,
  `agent_readonly.sqlite`, `cleaning_log.csv`, `csv/`.
- `checks.py` passes every number in the doc: cleaning log 731 (222 dates, 509 names); dim_team 38, dim_survey_period 3,
  dim_q12_item 12, dim_action 100, fact_survey_response 3,691, fact_survey_answer 43,346, fact_team_period 114,
  fact_action_followup 138, agg_team_item_means 1,368 (1,272 reportable), agg_team_hierarchy_means 570 (530),
  agg_team_engagement_outcomes 114, agg_team_composition 447; agent DB without personal columns, minimum n ≥ 5.
- `data/build_app_db.py` now runs the pipeline and builds `app.db` from `cleaned/engagement_clean.sqlite`. Its own copy of
  the cleaning rules was removed, so the rules live in one place. Every app.db table is byte-identical to the previous build.
- The app still never reads `agent_readonly.sqlite` or row-level data: agents receive inputs from code (AGENTS rule 3).

**UI (ui_reference v2)**
- Tokens: page #F7F7F5, ink #242729, action green #007A3D, brand #009C4E, bands per the table; Libre Franklin + Newsreader;
  radius 8/12; borders, no shadows. Replaces the earlier Apple-style palette (the apple-design skill stays for interaction only).
- One task per screen: "STEP N OF 4", task title, one sentence; sticky bottom bar with one primary action.
- Folded sections closed by default: Why these three?, See all 12 items, Before the meeting, Gallup guidance, Last time on Qxx,
  What the team said, See the evidence side by side, Summary for the record.
- No right-hand panel: "Ask the assistant" opens a drawer from the top bar.
- Sidebar labels are verbs (Dashboard, Read results, Prepare, Record decisions, Review, Score record, Decision history),
  white with a green bar on the current item; below 768 px it becomes a top bar.
- Dashboard = your next step + three numbers + one chart; need levels moved to Score record (with Download CSV).
- Decline badge says "Dropped 0.17"; async buttons show a spinner and "…ing" text; inline SVG icons, no glyph icons; skip link.
- Demo 0 scope from the manual: Change goal, Adjust the plan and Reschedule review buttons removed from the screens;
  next-step choices (Keep going, New focus) appear only after Confirm review.

**Build manual**
- Item 08: the key is read from `GW_AZURE_OPENAI_KEY`, with SPEC's `AZURE_OPENAI_API_KEY` as fallback.
- First review date defaults to meeting date + `REVIEW_DEFAULT_DAYS` on the server (SPEC 6.5).
- Items 01–09 are tracked in `docs/OPEN_ITEMS.md`; item 01 conflicts with the task file (see there).

### Tests

85 passed (new: `tests/test_cleaning.py`, first-review-date default). Browser: dashboard, results with goal, why-these-three,
kit with assistant drawer and "Last time on Q07", 375 px layout without horizontal scroll.

## 2026-10-14 · Earlier the same day

See `docs/PROGRESS.md` for the skeleton, the SPEC conformance pass and the bug hunt (database lock, duplicate cycles).
