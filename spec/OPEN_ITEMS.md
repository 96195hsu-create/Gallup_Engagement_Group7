# Open items

Every TBD default, Demo Profile override and open question (AGENTS.md "Source of truth").
The section → code → status map is `docs/log/SPEC_CONFORMANCE.md`. Code paths are relative to `backend/` (spec paths start with `spec/`).

## Spec changes the team must confirm

| # | item | current choice | source |
| --- | --- | --- | --- |
| 1 | Stack | Next.js (`frontend/`) + FastAPI (`api/`) + LangGraph chat router (`core/router.py`) instead of Streamlit + plain Python. SPEC 10, 12, 14 should be updated to match | Team decision 2026-10-14 (AGENTS.md "Stack change") |
| 2 | API key location | May live in git-ignored `.env`. The instructor's guide says not in configuration files, and task 02 says never in `.env`; exporting it in the shell also works | Team decision 2026-10-14 |
| 3 | Chat deployment | `gpt-5.4` first to judge quality, then try `gpt-5.4-mini` (task 02 default). `gpt-5.5` is not a deployment on gw-sb-07 | `config.py` `# TBD` |
| 4 | Reasoning effort | `medium`. `gpt-5.4` rejects the guide's `minimal` (allowed: none, low, medium, high, xhigh). Live-tested 2026-10-14 | `config.py`, `.env` |
| 5 | Q12 text in source | Loaded from `data/raw/` into `app.db`, never hard-coded (public repo). Task 02 §4.2 asks for `config.py` | This build |
| 6 | SPEC 2.1 wording | SPEC 2.1 is wrong for Q05 ("My supervisor…") and Q09 ("My associates or fellow employees…"); Q00 uses "company" (PDF/SPEC), the dataset says "organization". SPEC 2.1 should be corrected | Task 02 §4.2 |
| 7 | Skeleton-only message | `NOT_BUILT` "This part of the cycle isn't available in the preview yet." is not in SPEC 6.3. Remove when every Demo 0 action is built, or add to SPEC 6.3 | AGENTS rule 14 |
| 8 | Client-side error texts | "Can't reach the app server…" (UI, when the API is down) is not in SPEC 6.3 | AGENTS rule 14 |
| 9 | Dashboard, Score record | Read-only pages not in SPEC ("SPEC addition to confirm") | Task 02 §3 |
| 10 | LLM_TEMPERATURE | Defined (0.2) but not sent: GPT-5 deployments reject it | Task 02 §5 |
| 11 | explain_card inputs | Code passes the item view directly instead of letting the model call tools (SPEC 7.2 lists tools). Same information, fewer model round trips | This build |
| 13 | Assistant layout | ui_reference v2 puts the assistant in a drawer (no right-hand panel); SPEC 6.1 says "the chat box is on every screen": the drawer button is on every screen | ui_reference v2 |
| 12 | Output guard quote rule | Trailing punctuation inside quotes (`"…right,"`) is ignored when matching a source | `guard/output.py` |
| 17 | Business results colours | Green = better than the year before, yellow = no change, red = worse (verdict from the API). ui_reference D said green/yellow only, "no red"; changed at the team's request 2026-10-19 | Team request 2026-10-19 |
| 18 | Strengths and rises in green | The strength card, its pill and items that rose get a green frame or pill. ui_reference N kept them neutral; changed at the team's request 2026-10-19 | Team request 2026-10-19 |
| 15 | Survey overview favourite | Kept in the browser for the single demo user; SPEC table `user_preferences(user_id, overview_items, saved_at)` still to confirm | ui_reference G |
| 16 | Several cycles at once | Demo 1 concept only (ui_reference Q, `spec/design/screens/20_*`, `21_*`). Demo 0 keeps one active cycle per team | ui_reference Q |

## Build manual: the 9 decisions (docs/reference/build_manual.md §2)

| # | item | status in the repo |
| --- | --- | --- |
| 01 | Q12 wording | Q01–Q12 from `q12_items.csv`, locked by `test_q12_wording_follows_gallup_pdf`. **Conflict for Q00:** the manual says the dataset's "…organization…" is right; task 02 §4.2 says use the PDF's "…company…". We follow the task file (higher precedence) until the team decides |
| 02 | MIN_N | 5, texts updated |
| 03 | KPIs | 4 annual KPIs, "Next annual update" |
| 04 | Surveys | 2024/2025/2026 annual; DEMO_TODAY 2026-10-14 |
| 05 | Percentiles | cross-team Synthetic Benchmark, always labelled |
| 06 | Manager | "Demo Manager"; switcher lists all 38 teams |
| 07 | Deployments, API version | from `.env`; chat `gpt-5.4`, Responses API `2025-03-01-preview` (live-tested) |
| 08 | Key variable | `GW_AZURE_OPENAI_KEY`, fallback `AZURE_OPENAI_API_KEY` |
| 09 | Gallup PDFs, private repo | PDFs in `backend/rag/sources/` (git-ignored); repo is private |

## Demo Profile (task 02 §4, all `# DEMO PROFILE` in `config.py`)

| setting | value |
| --- | --- |
| Data source | `data/raw/` raw v3.4 via `pipeline/build_app_db.py`; SPEC's `data/generate.py` not built |
| Surveys | `2024-Annual`, `2025-Annual`, `2026-Annual`; date = `results_released` |
| MIN_N | 5 (team respondents), texts "…fewer than 5 people responded…" |
| DEMO_TODAY | 2026-10-14 |
| DEMO_MANAGER | "Demo Manager" (`# TBD`) |
| Team switcher | all teams, "Demo mode: all teams" |
| Team names | `teams.csv` as is |
| KPIs | four annual: Turnover rate, Absenteeism rate, Customer experience score, Quality score |
| KPI periods | annual windows; "Next annual update" replaces "Next quarterly update" |
| Percentiles | Synthetic Benchmark from the cross-team distribution per survey and item |
| Past actions | dataset `decision_history`, `management_actions`, `action_followups` (cleaned) |
| Q00 | `overall_satisfaction` 1.0–5.0 → 1–5 |
| Item n | non-empty answers |

## TBD defaults in use (SPEC 14)

`MIN_N_DISTRIBUTION = None` (distribution view hidden) · `PERCENTILE_BANDS` 75 / 50 · `REVIEW_DEFAULT_DAYS`, `KPI_CONVERSATION_DAYS`,
`KIT_DEFAULT_MINUTES` = 30 · KPI definitions per Demo Profile · review-completion edge cases per SPEC 4.14 · New focus = close cycle,
new cycle with the same goal · RAG documents d01–d04 only · evaluation scenarios later.

## Questions

- **Showcase team.** Candidate: **T006 Support Center - Evening**. In 2026 its picks are Q12 (strength) and Q07 and Q02 (opportunities). Q02 and Q07 have the Decline Indicator, and the overall result is the 71st percentile (Middle). Other options: T022 Digital Marketing (Q03 / Q11, Q06) and T003 Regional Sales - South (Q03 / Q07, Q06). No team reproduces SPEC's Q03 / Q02, Q06 exactly; demo scripts must quote what the app shows.
- Who writes `spec/prompts/shared_rules.md`, each prompt's "Must not" section, `spec/word_lists/profanity_en.txt` and `spec/word_lists/injection_patterns.txt`? They are stubs (`# TBD: owned by the team`).
- `MIN_N_DISTRIBUTION`: still None, so the response distribution view stays hidden.
