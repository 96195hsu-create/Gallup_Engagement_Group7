# Open items

This file lists every TBD default, every Demo Profile override and every open question (AGENTS.md "Source of truth").
Which code covers each SPEC section, and its status, is in `docs/log/SPEC_CONFORMANCE.md`. Code paths are relative to `backend/` (spec paths start with `spec/`).

## Spec changes the team must confirm

| # | item | current choice | source |
| --- | --- | --- | --- |
| 1 | Stack | Next.js (`frontend/`) + FastAPI (`api/`) + a LangGraph chat router (`core/router.py`), instead of Streamlit and plain Python. SPEC 10, 12, 14 should be updated to match | Team decision 2026-10-14 (AGENTS.md "Stack change") |
| 2 | API key location | The key may be kept in the git-ignored `.env`. The instructor's guide says keys do not belong in configuration files, and task 02 says never in `.env`. Exporting the key in the shell also works | Team decision 2026-10-14 |
| 3 | Chat deployment | **Decided 2026-10-19:** `gpt-5.4` for every mode; `gpt-5.4-mini` only if the team later picks it for simple modes such as `classify`. `gpt-5.5` is not a deployment on gw-sb-07 | Task 03 section 2, AGENTS.md |
| 4 | Reasoning effort | Task 03 and the handbook say `minimal`, but a live test on 2026-10-14 found `gpt-5.4` rejects `minimal` (it allows none, low, medium, high and xhigh). The code keeps `medium`; **the team needs to choose** another allowed value or another deployment. To revisit in task 03 B5 | `config.py`, task 03 section 2 |
| 5 | Q12 text in source | The question text is loaded from `data/raw/` into `app.db` and never hard-coded, because the repo is public. Task 02 §4.2 asks for it in `config.py` | This build |
| 6 | SPEC 2.1 wording | SPEC 2.1 has the wrong text for Q05 ("My supervisor…") and Q09 ("My associates or fellow employees…"). For Q00, the PDF and SPEC say "company" while the dataset says "organization". SPEC 2.1 should be corrected | Task 02 §4.2 |
| 7 | Skeleton-only message | The `NOT_BUILT` message "This part of the cycle isn't available in the preview yet." is not in SPEC 6.3. Remove it once every Demo 0 action is built, or add it to SPEC 6.3 | AGENTS rule 14 |
| 8 | Client-side error texts | The UI shows "Can't reach the app server…" when the API is down. This text is not in SPEC 6.3 | AGENTS rule 14 |
| 9 | Dashboard, Score record | Read-only pages that are not in SPEC ("SPEC addition to confirm") | Task 02 §3 |
| 10 | LLM_TEMPERATURE | Set to 0.2 but not sent, because GPT-5 deployments reject it | Task 02 §5 |
| 11 | explain_card inputs | The code passes the item view to the model directly instead of letting the model call tools (SPEC 7.2 lists tools). The model gets the same information with fewer round trips | This build |
| 13 | Assistant layout | ui_reference v2 puts the assistant in a drawer, with no right-hand panel. SPEC 6.1 says "the chat box is on every screen", so the drawer button is on every screen | ui_reference v2 |
| 12 | Output guard quote rule | When a quote is matched to its source, punctuation at the end inside the quotes (`"…right,"`) is ignored | `guard/output.py` |
| 17 | Business results colours | Green means better than the year before, yellow means no change and red means worse; the API gives the verdict. ui_reference D said green and yellow only ("no red"). Changed at the team's request 2026-10-19 | Team request 2026-10-19 |
| 18 | Strengths and rises in green | The strength card, its pill and the items that rose get a green frame or pill. ui_reference N kept them neutral. Changed at the team's request 2026-10-19 | Team request 2026-10-19 |
| 15 | Survey overview favourite | **Done in task 03 A5:** stored per team in `team_view_prefs(team_id, favourite_items_json, favourite_charts_json)` (SPEC v1.5). Save and Reset ask first with `CONFIRM_SAVE_DEFAULT` / `CONFIRM_RESET_DEFAULT`. `favourite_charts_json` is saved as an empty list until the UI lets the manager pick charts | SPEC v1.5 3.1, 6.4 |
| 19 | "Favourite" or "Favorite" | SPEC 6.3 and task 03 spell it "Favourite" (fixed messages are shown word for word). The team asked on 2026-10-19 for the US spelling, so the Survey overview buttons and labels say "Favorite", while the confirm questions say "Favourite view". **Pick one spelling**; if "Favorite", change SPEC 6.3 (`SCREEN_REQUEST_UNSUPPORTED`, `CONFIRM_SAVE_DEFAULT`) | Task 03 A2, A5 |
| 20 | Upload messages | Task 03 A4 asks for "a clear message" for wrong files; SPEC 6.3 has none. Added `UPLOAD_TYPE`, `UPLOAD_TOO_LARGE`, `UPLOAD_UNREADABLE` in `core/messages.py`, marked "not in SPEC 6.3 yet". Add them to SPEC 6.3 or give the wording | Task 03 A4, AGENTS rule 14 |
| 21 | `.docx` without `python-docx` | `.docx` is read with Python's standard library (a .docx is a zip of XML), so no new dependency was needed and no approval is pending. PDFs use `pypdf` (allowed). Limit 2 MB | Task 03 A4 |
| 22 | MIN_N 4 and the cleaned layer | The app uses MIN_N = 4 for results, levels, ranking and the Synthetic Benchmark (task 03). The cleaned layer (`spec/cleaned_layer_v1.0.md`) still marks a team-year "reportable" at n ≥ 5, and its demographic composition table still hides groups under 5. The app does not use those two, so they were left as designed. Change the cleaned-layer design if the team wants 4 there too | Task 03 A1 |
| 23 | Chat `navigate` | Chat never moves the screen. The `navigate` intent now only offers a "Go to {screen}" button the manager clicks (task 03 A2). SPEC 6.1 still says "set `active_screen`" | Task 03 A2 |
| 24 | ui_reference section S | Task 03 points to "`docs/reference/ui_reference.md` section S (describes the running app)". The repo's `spec/ui_reference.md` has no section S yet; please add it if it exists | Task 03 section 1 |
| 25 | SPEC v1.5 differences left for Part B | Message keys still from v1.3 (`NEXT_QUARTERLY_UPDATE`, `EMPTY_SCREEN_*`; v1.5 uses `NEXT_ANNUAL_UPDATE`, `EMPTY_STEP_*`); metric id `customer_experience_score` (v1.5: `customer_experience`); several active cycles, carry-overs, reminders tables; Interface Agent leftovers in `agents/schemas.py`. Not changed in Part A | Task 03 Part B |
| 26 | Smaller text and spacing | The team asked on 2026-10-19 for smaller text and proportions overall. The root size is now 15 px, titles 28 px (ui_reference says 36 px), the green button text 16 px (ui_reference says 19 px), the sidebar 240 px. The 12 px minimum is kept. Update `spec/ui_reference.md` if the team keeps these sizes | ui_reference "Look", rule N |
| 27 | Chart choice on Survey overview | Team idea 2026-10-19. The manager picks how the selected items are drawn: heatmap (default), or line chart (at most `LINE_MAX_ITEMS` = 5 items, for comparing trends); change bars are only the "Change by item" chart, so they are not repeated; the four need levels can be a table or a line chart. Since 2026-10-20 the former "More charts" are in the same chooser: Selected items, Change by item, Need levels, Overall engagement, at most `MAX_CHARTS` = 3 at once (Selected items only by default); a quick pick "All 12 + Overall" adds Q00. The choice is saved with the Favourite as chart codes `selected_items`, `change_by_item`, `need_levels`, `cross_period_trends` (SPEC 6.4 names) plus `items_heatmap`, `items_line`, `need_levels_line` (not in SPEC 6.4 yet). The back end refuses a line chart with more than 5 items and more than 3 charts. Add these to SPEC 6.4 if the team keeps them. Text-to-SQL for the chatbot is planned but not started | SPEC 6.4, `core/view_prefs.py` |
| 28 | Review answers as buttons | Instructor feedback 2026-10-21: in Step 7 the manager clicks Yes, Partially or No for "Did we do what we said?" and "Did it make a difference?" instead of typing. A note in the team's words is optional. The answer is still saved as text (`answer_did_we_do_it` = "Partially" or "Partially. {note}"), so the `Review` record and "Confirm review" (both answers non-empty) are unchanged. SPEC 5.2 / 6 could say this | SPEC 3.3 `Review`, 5.2 |
| 16 | Several cycles at once | Only a Demo 1 concept for now (ui_reference Q, `spec/design/screens/20_*`, `21_*`). Demo 0 keeps one active cycle per team | ui_reference Q |

## Build manual: the 9 decisions (docs/reference/build_manual.md §2)

| # | item | status in the repo |
| --- | --- | --- |
| 01 | Q12 wording | Q01–Q12 come from `q12_items.csv` and are locked by `test_q12_wording_follows_gallup_pdf`. **Conflict for Q00:** the manual says the dataset's "…organization…" is right, while task 02 §4.2 says to use the PDF's "…company…". We follow the task file, which ranks higher, until the team decides |
| 02 | MIN_N | 5, with the texts updated |
| 03 | KPIs | 4 annual KPIs, "Next annual update" |
| 04 | Surveys | 2024/2025/2026 annual; DEMO_TODAY 2026-10-14 |
| 05 | Percentiles | Synthetic Benchmark across teams, always labelled |
| 06 | Manager | "Demo Manager"; the switcher lists all 38 teams |
| 07 | Deployments, API version | Read from `.env`. Chat uses `gpt-5.4` with the Responses API `2025-03-01-preview` (live-tested) |
| 08 | Key variable | `GW_AZURE_OPENAI_KEY`, with `AZURE_OPENAI_API_KEY` as the fallback |
| 09 | Gallup PDFs, private repo | The PDFs are in `backend/rag/sources/` (git-ignored); the repo is private |

## Demo Profile (task 02 §4, all `# DEMO PROFILE` in `config.py`)

| setting | value |
| --- | --- |
| Data source | Raw v3.4 from `data/raw/`, built by `pipeline/build_app_db.py`. SPEC's `data/generate.py` is not built |
| Surveys | `2024-Annual`, `2025-Annual`, `2026-Annual`; the survey date is `results_released` |
| MIN_N | 5 (team respondents); texts say "…fewer than 5 people responded…" |
| DEMO_TODAY | 2026-10-14 |
| DEMO_MANAGER | "Demo Manager" (`# TBD`) |
| Team switcher | all teams, labelled "Demo mode: all teams" |
| Team names | `teams.csv` as is |
| KPIs | four annual: Turnover rate, Absenteeism rate, Customer experience score, Quality score |
| KPI periods | annual windows; "Next annual update" replaces "Next quarterly update" |
| Percentiles | Synthetic Benchmark from the distribution across teams, per survey and item |
| Past actions | the dataset's `decision_history`, `management_actions`, `action_followups` (cleaned) |
| Q00 | `overall_satisfaction` 1.0–5.0 → 1–5 |
| Item n | the number of non-empty answers |

## TBD defaults in use (SPEC 14)

- `MIN_N_DISTRIBUTION = None`, so the distribution view is hidden.
- `PERCENTILE_BANDS` 75 / 50.
- `REVIEW_DEFAULT_DAYS`, `KPI_CONVERSATION_DAYS`, `KIT_DEFAULT_MINUTES` = 30.
- KPI definitions follow the Demo Profile.
- Review-completion edge cases follow SPEC 4.14.
- New focus = close the cycle, then start a new cycle with the same goal.
- RAG documents d01–d04 only.
- Evaluation scenarios come later.

## Questions

- Which team should the demo show? The candidate is **T006 Support Center - Evening**. In 2026 its picks are Q12 (strength) and Q07 and Q02 (opportunities). Q02 and Q07 have the Decline Indicator, and the overall result is the 71st percentile (Middle). Other options: T022 Digital Marketing (Q03 / Q11, Q06) and T003 Regional Sales - South (Q03 / Q07, Q06). No team reproduces SPEC's Q03 / Q02, Q06 exactly, so demo scripts must quote what the app shows.
- Who writes `spec/prompts/shared_rules.md`, each prompt's "Must not" section, `spec/word_lists/profanity_en.txt` and `spec/word_lists/injection_patterns.txt`? They are stubs (`# TBD: owned by the team`).
- `MIN_N_DISTRIBUTION` is still None, so the response distribution view stays hidden.
