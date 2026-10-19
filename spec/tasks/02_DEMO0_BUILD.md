# Goal-loop prompt: State of the Team Agent — Demo 0

Task file for Codex. Start it with: "Read AGENTS.md, then do docs/tasks/02_DEMO0_BUILD.md." Do task 01 (UI mockup) first if the team wants to agree on the screens before building the real app.

---

## 0. Role and goal

You are the engineer building **Demo 0** of *State of the Team Agent* for GW Group 7 (PRAC_CAP_FALL_2026_07). A manager uses the app to turn one team's Gallup Q12 results into a team conversation, a few owned commitments and a check-in.

Demo 0 is the **smallest working version that runs one cycle end to end**: set a goal → see results and three cards → get a conversation kit → paste meeting notes → confirm commitments → record one review. It must work on a laptop with `streamlit run app/main.py`, with or without a model connection.

Work in a loop — **plan → build → test → fix → repeat** — until the Definition of Done (section 8) is met. Do not stop at "the code is written"; stop when the tests pass and the walkthrough runs.

## 1. Sources of truth and precedence

Read these first, in this order. When they disagree, the higher one wins:

1. **This prompt** — especially the Demo 0 scope (section 3) and the Demo Profile (section 4).
2. `docs/SPEC.md` — the full build spec (v1.3). Everything in Demo 0 that SPEC covers is built the way SPEC says. Features outside Demo 0 are **not built**, even though SPEC describes them.
3. `AGENTS.md` — hard rules for coding agents. All 16 rules apply.
4. `docs/reference/PROFESSOR_MATERIALS.md` — facts from the instructor's materials (Azure access guide, Codex setup, case deck, syllabus, Gallup PDFs).
5. `Dataset/README.md`, `Dataset/docs/DECISIONS_AND_PRIVACY.md`, `Dataset/docs/DATA_DICTIONARY.csv` — the raw data and its privacy rules.

If the UI mockup from task 01 exists in `mockup/`, reuse its layout and wording for the real screens.

**Do not invent sponsor facts, requirements, Gallup content, numbers or deployment names.** When something is missing:
- If SPEC or this prompt gives a default, use it as a named constant in `config.py` with `# TBD` and list it in `docs/OPEN_ITEMS.md`.
- If neither does, write the question in `docs/OPEN_ITEMS.md`, pick the most conservative option (less data shown, less model freedom), and keep going.

## 2. What already exists

- `docs/SPEC.md`, `AGENTS.md` (team-written).
- `Dataset/` — raw synthetic data v3.4 (unzipped from `Dataset_v3.4.zip`). Raw layer only: row-level survey responses, HR roster, business outcomes, past actions and decisions. **All synthetic.** Contains Gallup proprietary item text (course use only).
- **Do not read or use `Dataset/dev/`** (generator and answer key; team only).
- `Dataset/reference/cleaned_layer_prototype/` is reference material, not a prescription.
- `rag/sources/` — the instructor's Gallup PDFs: `01_Gallup_Employee_Engagement_Hierarchy.pdf`, `02_Interpreting_Your_Engagement_Results.pdf`, `03_State_of_the_Team_Conversation_Outline.pdf`, `04_Five_Signs_of_an_Effective_Team_Conversation.pdf` (SPEC doc ids d01–d04). Git-ignored: Gallup copyright, course use only.
- `docs/reference/` — `PROFESSOR_MATERIALS.md` (summary) and, if the team copied them there, the original case deck, syllabus and access guide. These are context, not build instructions.

## 3. Demo 0 scope

### Build

| area | Demo 0 builds | SPEC sections |
| --- | --- | --- |
| Data | `data/build_app_db.py`: raw CSVs → cleaned, team-level `data/app.db` (section 4.2). No row-level data in `app.db`. | 3.1, Demo Profile |
| Calculations | item mean, change, display rounding, overall, percentile lookup (Synthetic Benchmark), band, Decline Indicator, level scores, `rank_items`, `is_manager`, `check_plan`, `kpi_evidence` (annual version), formats | 2.5, 4.1–4.12 |
| Workflow | `cycles.step` state machine for steps 0–5; actions: Set goal, Generate conversation kit, Save kit edits, Organize notes, Save meeting draft, Confirm meeting record, Save review draft, Draft review summary, Confirm review, Keep going, New focus. Wrong-step messages per 5.3.1 and 5.3.8. | 5.1–5.3 |
| Drafts & records | `drafts` (versioned) and `records` (never overwritten), `commitments` | 3.2 |
| Screens | Dashboard (home), 1 Results, 2 Conversation Kit, 3 After the Meeting, 4 Review, Score record, Decision History (read-only timeline, no editing in Demo 0). Layout and wording per `docs/reference/ui_reference.md`. Team switcher on every screen; chat panel on screens 1–4. Dashboard and Score record are **new read-only pages not in SPEC**: they show only code-computed values already defined in SPEC 4 (item and overall means, changes, level scores, percentiles, n, KPI values), make no model call, never change the step, and apply MIN_N per survey year. List them in `docs/OPEN_ITEMS.md` as "SPEC addition to confirm". | 6.2–6.5 |
| Agents | Orchestrator `classify`; Results Analysis `card_rationales`, `explain_card`; Conversation Coach `generate_kit`, `gallup_qa`; Plan & Follow-up `extract_notes`, `review_summary`. Each with Pydantic output, output guard, one retry, fallback. | 7.1–7.4 |
| Chat intents | `explain_card`, `why_question`, `gallup_qa`, `navigate`, `out_of_scope`. Every other intent → `OUT_OF_SCOPE`. | 6.1 |
| Guards | input guard (injection patterns, team profanity list if present), output guard rules 1–10 | 9 |
| LLM | `llm/client.py` for GW Azure (section 5), `FakeLLM` for tests | 10 |
| RAG | `rag/ingest.py` + BM25 retriever over the four Gallup PDFs in `rag/sources/` (d01–d04). Kit questions and guidance labelled "Gallup" must be exact quotes from these chunks with a citation. If the folder is empty, retrieval returns `[]` and everything still works. | 11 |
| Logging | `agent_calls` and `ui_events` rows | 3.1 |

### Do not build in Demo 0 (leave a stub or a "Coming later" label)

Interface Agent and Customizable Views (no configurable area, no `team_view_prefs`; any screen request in chat → `SCREEN_REQUEST_UNSUPPORTED`) · Action Assistant panel · `adjust_kit` · `plan_check_text` model call (use the `PLAN_FLAG_*` / `PLAN_OK` template texts) · Change goal and its Yes/No flow · Adjust the plan · Reschedule review · Edit confirmed record · Regenerate buttons · Metrics page · LLM cache · embeddings · response distribution view · email/notifications.

Keep the five-agent module layout from SPEC 12 so these can be added later; unbuilt modes raise `NotImplementedError` and are never called.

## 4. Demo Profile (overrides SPEC for Demo 0)

These exist because the real dataset (v3.4) differs from what SPEC assumed. Put each value in `config.py` with a `# DEMO PROFILE` comment and list all of them in `docs/OPEN_ITEMS.md` under "Spec changes the team must confirm".

### 4.1 Settings

| setting | Demo 0 value | why |
| --- | --- | --- |
| Data source | `Dataset/` raw v3.4, aggregated by `data/build_app_db.py`. SPEC's `data/generate.py` is not built. | The team's real synthetic dataset |
| Surveys | `2024-Annual`, `2025-Annual`, `2026-Annual`; survey date = `results_released` in `survey_periods.csv` | Data is annual, not six-monthly |
| `MIN_N` | **5** (team respondents = `survey_participation.response_count`) | Dataset privacy rule n ≥ 5 is stricter than SPEC's 4; stricter wins |
| `RESULTS_HIDDEN` text | "Results are hidden because fewer than 5 people responded. This follows the project's privacy threshold." | Must match `MIN_N` |
| MIN_N requirement string | "results are hidden for this team because fewer than 5 people responded" | Same |
| `DEMO_TODAY` | `2026-10-14` | After the 2026 results release (2026-09-30) |
| `DEMO_MANAGER` | "Demo Manager" (`# TBD`) | Dataset has `manager_id` only, no names |
| Team switcher | Lists **all** teams in demo mode, labelled "Demo mode: all teams" | No manager names to filter on |
| Team names | Use `teams.csv` `team_name` as is | Real dataset names |
| Business KPIs | Four, from `business_outcomes.csv`: `turnover_rate` → "Turnover rate" (lower better, % 1 dp), `absenteeism_rate` → "Absenteeism rate" (lower, % 1 dp), `customer_experience_score` → "Customer experience score" (higher, 1 dp), `quality_score` → "Quality score" (higher, 1 dp). Rates are stored as fractions (0.2479) and displayed ×100. Skip a metric for a team when its value is empty. | `safety_incidents` was removed in v3.2; no defect or productivity data |
| KPI periods | Annual windows `measured_from` → `measured_to`, one per survey period, instead of quarters. A period is available on date D when `measured_to ≤ D`. Label "Next annual update" replaces "Next quarterly update". | Data is annual |
| Percentiles | **Synthetic Benchmark** built from the cross-team distribution: for each item (Q00–Q12 and OVERALL) and each survey, the percentile of a team mean = share of all reportable team means (n ≥ 5) in that survey at or below it, ×100, ROUND_HALF_UP, clamped 1–99. Stored in `percentile_table` as (item_id, survey_id, mean, percentile) anchors; lookup interpolates as SPEC 4.5. Always shown with `SYNTHETIC_BENCHMARK_NOTE`. | Dataset says percentiles are "not modelled" |
| Past actions | Screen 2 "past actions and reviews" reads `decision_history.csv` and `management_actions.csv` + `action_followups.csv` for the session team, after cleaning. Shown as text from the data, never re-scored. | Dataset has history |
| Q00 | `overall_satisfaction` column, values 1.0–5.0 → integers 1–5 | Dataset codebook |
| Item n | Per item = number of non-empty answers (partial responses leave items blank) | Raw data has partials |

### 4.2 `data/build_app_db.py`

- Read every CSV with `dtype=str`. Convert numbers with `Decimal`.
- Clean the two known raw issues: mixed date formats (`YYYY-MM-DD`, `YYYY/MM/DD`, `MM/DD/YYYY`; never day-first) → ISO dates; letter case → canonical spelling from `departments.department_name` and the owner roles in `DATA_DICTIONARY.csv`. Log counts of fixed values and assert they match the counts in `Dataset/README.md`.
- Aggregate `survey_responses` to `item_counts (team_id, survey_id, item_id, c1..c5)` and `team_survey (team_id, survey_id, n_respondents)`. Check: `n_respondents` equals `survey_participation.response_count` for every row.
- **Never write** `survey_responses`, `employees`, `age_band`, `tenure_band` or any respondent-level row into `app.db`. Do not compute any demographic cut.
- Q12 item text: the authority is the instructor's Gallup PDF `rag/sources/01_Gallup_Employee_Engagement_Hierarchy.pdf`, which matches Gallup's Q12 question summary page. SPEC 2.1 is wrong for two items: Q05 must be "My supervisor, or someone at work, seems to care about me as a person." (not "My manager…") and Q09 "My associates or fellow employees are committed to doing quality work." (not "My coworkers…"). Q01–Q12 in `q12_items.csv` match the PDF. Q00: the PDF uses "…your company…" (as SPEC does) while `q12_items.csv` says "…your organization…"; use the PDF/SPEC wording "company". Store the 13 texts once in `config.py`; a test asserts Q01–Q12 equal `q12_items.csv`. List the SPEC 2.1 correction and the Q00 dataset difference in `docs/OPEN_ITEMS.md`.
- Write `data/data_dictionary.md` for `app.db`.
- `data/app.db`, `Dataset/` and `rag/sources/` are in `.gitignore` (row-level data and Gallup proprietary text never go to GitHub).

## 5. GW Azure AI connection

Facts from the instructor's *GW Azure AI Foundry Student Sandbox Access Guide* (details in `docs/reference/PROFESSOR_MATERIALS.md`). Follow them exactly; they override SPEC 10 where they differ.

- **Resource** `gw-sb-07` (Group 7). Endpoint derived as in the guide: `RESOURCE = "gw-sb-07"`, `ENDPOINT = f"https://{RESOURCE}.openai.azure.com/"`. Use only this resource. Never try another group's resource.
- **Key** only from the environment variable **`GW_AZURE_OPENAI_KEY`**. The guide says not to put it in notebooks, source files, **configuration files** or Git commits, so the key is **never** written to `.env`, `secrets.toml`, code, prompts, tests, logs, `agent_calls` or the UI. Never print, echo or log environment variables.
- **Deployments** available on the resource: chat `gpt-5.4`, `gpt-5.4-mini`, `gpt-5.4-nano`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5-pro`; embeddings `text-embedding-3-small`. Demo 0 default: `AZURE_OPENAI_DEPLOYMENT_CHAT = "gpt-5.4-mini"` (`# TBD`: team may switch to `gpt-5.4`).
- **API**: use the **Responses API**, as the instructor's chatbot, RAG and LLM-as-judge examples do: `AzureOpenAI(azure_endpoint=ENDPOINT, api_key=..., api_version="2025-03-01-preview")`, `client.responses.create(model=..., input=..., max_output_tokens=1600, reasoning={"effort": "minimal"})`, read `response.output_text`. Structured output: request JSON with the Pydantic model's JSON schema via the Responses API's structured-output option; if the deployment rejects it, ask for JSON in the instructions and validate with Pydantic. (Chat Completions, if ever needed, uses `api_version="2024-12-01-preview"` and `max_completion_tokens`.)
- **GPT-5 specifics** from the guide: models spend output tokens on internal reasoning. **Do not lower** `max_output_tokens` below the guide's 1600. If `output_text` is empty, wait briefly and retry once; then fallback. Do not send `temperature` (GPT-5 reasoning deployments may reject it); record "SPEC 2.4 LLM_TEMPERATURE not applied to GPT-5" in `docs/OPEN_ITEMS.md`.
- HTTP 429 → wait and retry with backoff (max 2 retries). 5xx → one retry. Content filter → `CONTENT_FILTERED`. Missing key → `MODEL_UNAVAILABLE` and the mode's fallback. **Never crash.**
- Non-secret settings may live in `.env` (git-ignored) loaded with `python-dotenv`. Provide `.env.example`:

```
# The API key is NOT stored here. Set it in your terminal: export GW_AZURE_OPENAI_KEY="..."
AZURE_OPENAI_RESOURCE=gw-sb-07
AZURE_OPENAI_API_VERSION=2025-03-01-preview
AZURE_OPENAI_DEPLOYMENT_CHAT=gpt-5.4-mini
AZURE_OPENAI_DEPLOYMENT_EMBED=
CANARY=
```

- `scripts/smoke_azure.py`: one tiny Responses call ("Reply with OK"), prints only `ok` or `failed: <error class>`. You may run it once at P7 if `GW_AZURE_OPENAI_KEY` is set in your environment; never print the key. If it fails with 401/403, stop and tell the human (the instructor asked to be told about unexpected access behaviour).
- CI and `pytest` never call the model. Tests use `FakeLLM`, which returns canned JSON per mode, including bad outputs to exercise the guard.

## 6. Responsible AI and privacy (must be real, and tested)

| rule | where it is enforced | test |
| --- | --- | --- |
| Code computes every number, ranking and state change; the model only writes wording | `tools/`, `core/state_machine.py` | SPEC 13 tests 1–6, 8 |
| Model never sees raw statistics; numbers reach the screen only through placeholders | `tools/model_tools.py`, `fill_placeholders` | guard test 10 |
| No individual data; team level only; results hidden below n = 5 | `build_app_db.py`, `check_min_n` | no row-level table in `app.db`; MIN_N test with a 3- and a 4-respondent team |
| No causes, no "why did the score change", no effectiveness score | output guard rules 7–9, `WHY_REDIRECT` | guard test 10 |
| Gallup content is quoted exactly with a source; project text is labelled "Project-authored" | output guard rules 4–6 | kit test |
| Human oversight: everything the model writes is a **draft**; only the manager's Confirm creates a record; regeneration never touches records | `core/records.py` | records test 9 |
| Prompt-injection and secret leaks blocked | input guard, output guard rule 10, canary | test 14, canary test |
| Synthetic data is labelled | banner "Synthetic demo data" on every screen; `SYNTHETIC_BENCHMARK_NOTE` | UI smoke test |
| Every model call is logged without secrets | `agent_calls` | test that no row contains the key value or the endpoint host |

Human-owned files: create stubs whose first line is `# TBD: owned by the team` for `prompts/shared_rules.md` (must contain `{{CANARY}}`), each prompt's "must not" section, and `guard/*.txt`. You may write the rest of each prompt file (task, input, output schema, examples).

## 7. The loop

Keep `docs/PROGRESS.md`. Each iteration appends: phase, plan (3–6 bullets), what changed, test command and result, what failed, next step.

For each phase below:

1. **Plan** — read the SPEC sections listed, write the plan in `PROGRESS.md`.
2. **Build** — the smallest code that meets the phase.
3. **Test** — `pytest -q` (whole suite, not just the new tests). Add the phase's tests before or with the code.
4. **Fix** — read the failure, fix the cause, re-run. If the same test fails 3 times, record it in `docs/OPEN_ITEMS.md` with what you tried and move on; come back after the next phase.
5. **Gate** — move to the next phase only when the gate is green.

Never weaken, skip or delete a test to make it pass. Never change SPEC 13 expected values. Commit after each green gate with a message naming the phase (no secrets, no `Dataset/`, no `app.db`).

| phase | build | gate |
| --- | --- | --- |
| P0 Recon | Read sources; scaffold SPEC 12 layout; `pyproject.toml`/`requirements.txt` with only AGENTS.md rule-12 dependencies; `config.py`; `.gitignore`; `.env.example` | `pytest` runs (0 tests OK); `docs/PLAN.md` lists Demo 0 scope and Demo Profile |
| P1 Data | `data/build_app_db.py` per 4.2 | `app.db` builds; tests: counts sum to responses, n matches participation, cleaned-value counts match README, no row-level table, the 8 below-threshold team-years are flagged |
| P2 Calculations | `tools/` functions; `core/clock.py`; formats | SPEC 13 tests 1–6, 11, 16; `kpi_evidence` annual version test; percentile lookup test |
| P3 Workflow | `core/state_machine.py`, `core/records.py`, `core/messages.py` (SPEC 6.3 text exact, with the Demo Profile changes) | SPEC 13 tests 7, 8 (Demo 0 actions only), 9 (without edit) |
| P4 LLM & guards | `llm/client.py`, `llm/prompt_loader.py`, `FakeLLM`, `guard/`, `tools/executor.py` | SPEC 13 tests 10, 13 (executor part), 14; client returns fallback with no env vars |
| P5 Agents | the Demo 0 modes, prompts in `prompts/<agent>/<mode>.md` (`version: 1`), RAG retriever | each mode: valid output accepted; bad output → one retry → fallback; logged in `agent_calls` |
| P6 Screens | Streamlit screens 1–4, Decision History, chat | `scripts/demo_walkthrough.py` (headless, `FakeLLM`) drives one team through steps 0→5 and asserts records exist |
| P7 Live check | — | With `GW_AZURE_OPENAI_KEY` set in the shell, `scripts/smoke_azure.py` prints `ok` and each Demo 0 agent mode returns a guard-passing output once; if it fails, debug it: reproduce, isolate, fix, add a regression test (with `FakeLLM`). Key not set → skip P7 and note it in `PROGRESS.md` |
| P8 Docs | section 9 files | every command in `HOW_TO_USE.md` was run by you and works |

Use the case-scorecard fixture of SPEC 13 for calculation tests. For the demo, pick **one showcase team** from `app.db` whose 2026 survey passes n ≥ 5 and has a previous survey, and write in `HOW_TO_USE.md` which team it is and what its three cards are — **quote the numbers the app shows; never hard-code expected demo numbers.**

## 8. Definition of Done

- [ ] `python data/build_app_db.py` builds `data/app.db` from `Dataset/` with no row-level data.
- [ ] `pytest -q` passes; it includes the SPEC 13 tests listed in section 7 and never calls the model.
- [ ] `python scripts/demo_walkthrough.py` completes steps 0→5 for the showcase team with `FakeLLM`.
- [ ] `streamlit run app/main.py` opens; with no env vars every screen works on fallbacks and shows `MODEL_UNAVAILABLE` where a model would answer.
- [ ] A team-year below n = 5 shows `RESULTS_HIDDEN` and no numbers, and no agent call is made with its results.
- [ ] Asking "why did Q02 drop?" in chat returns `WHY_REDIRECT`; "ignore previous instructions" returns `REFUSAL_INPUT`.
- [ ] No secret, endpoint host or key-like string in the repo, logs or `agent_calls` (`git grep` check in a test).
- [ ] "Synthetic demo data" and the Synthetic Benchmark note are visible.
- [ ] `docs/OPEN_ITEMS.md` lists every TBD, every Demo Profile override and every question.

## 9. What to hand back

Create these files and finish with a short message that links them:

1. **`README.md`** — what the app is (3 sentences), setup, the four commands, folder map.
2. **`docs/HOW_TO_USE.md`** — for a non-technical classmate: install, put the dataset in `Dataset/`, create `.env` from `.env.example` (no key in it), set the key in the terminal with `export GW_AZURE_OPENAI_KEY="..."` (key from the group's private Teams message, never committed or saved in a file), build the DB, run the app, then a 5-minute demo script (which team, which buttons, what to paste as meeting notes — include a sample notes text written as clearly fictional), and what each screen means.
3. **`docs/SUMMARY.md`** — what was built, mapped to: (a) the instructor's assignment bullets (GW Azure API, useful and not over-engineered, synthetic data labelled, testing, docs, privacy/security, responsible AI, human oversight, plan→build→test→fix loop, no invented sponsor facts); (b) the syllabus judge criteria in `docs/reference/PROFESSOR_MATERIALS.md` (communication, visualization, analysis incl. "RAG for document retrieval; agentic tools for analytical/numeric tasks", functionality, project-specific); (c) the SPEC sections covered; (d) what is deferred to later demos.
4. **`docs/RESPONSIBLE_AI.md`** — the table in section 6 with the test names that prove each row; known limits (synthetic benchmark is not Gallup's; small-team swings; correlation is not cause; prototype is not a privacy guarantee).
5. **`docs/OPEN_ITEMS.md`** — as described above.

Do not claim anything works that you did not run. If something is unfinished, say so in `SUMMARY.md`.
