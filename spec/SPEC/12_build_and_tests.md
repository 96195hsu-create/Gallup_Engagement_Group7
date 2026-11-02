> SPEC v1.7 (2026-10-22), section 12 Repository, 13 Acceptance tests, 14 Open items and defaults. Verbatim team text; do not reword.

## 12. Repository

The existing repository layout wins: a Next.js front end (routes in 5.1 and 6.6) and a FastAPI back end. Map it first in `docs/CODEMAP.md`. New back-end Python modules use these names:

```text
config.py          (back-end settings, 2.4)
core/              state_machine.py, records.py, router.py, messages.py, clock.py, views.py, usage.py
agents/            orchestrator.py, results_analysis.py, coach.py, plan_followup.py
tools/             stats.py, ranking.py, levels.py, plan_check.py, evidence.py, history.py, cycles.py, reminders.py, notes_files.py, names.py, chat_tools.py, sql_sandbox.py, executor.py
rag/               ingest.py, retriever.py, sources/ (git-ignored), chunks.jsonl
guard/             input.py, output.py, chat_output.py, defaults.py, *.txt
llm/               client.py, prompt_loader.py, fake.py
notifications/     sender.py (no-op)
data/              build_app_db.py, build_agent_db.py, data_dictionary.md, app.db, agent.db (both git-ignored)
prompts/           shared_rules.md, <agent>/<mode>.md
tests/             fixtures/case_scorecard.csv, test_*.py
evals/             chat_eval_set.yaml (Chat eval set), flow_scenarios.yaml (Flow scenario set)
scripts/           demo_walkthrough.py, smoke_azure.py
```

**Dependencies.**
- Python: fastapi, uvicorn, pydantic, pandas, numpy, pypdf, rank-bm25, pytest, httpx (test client), openai, python-dotenv.
- `python-docx` only after team approval. SQL parsing for the sandbox uses Python's `sqlite3` authorizer and simple checks, not a new package.
- Front end: as already in the repository; ask before adding.

## 13. Acceptance tests

### 13.1 Pure-function tests (fixture, not shown in the UI)

`tests/fixtures/case_scorecard.csv` (`dtype=str` → `Decimal`) holds the course case scorecard (mean / previous / percentile):

| item | mean | previous | percentile |
| --- | --- | --- | --- |
| Q01 | 4.63 | 4.65 | 67 |
| Q02 | 4.21 | 4.38 | 55 |
| Q03 | 4.57 | 4.50 | 81 |
| Q04 | 4.33 | 4.20 | 77 |
| Q05 | 4.60 | 4.42 | 73 |
| Q06 | 4.39 | 4.34 | 72 |
| Q07 | 4.36 | 4.25 | 77 |
| Q08 | 4.51 | 4.48 | 75 |
| Q09 | 4.45 | 4.37 | 70 |
| Q10 | 4.55 | 4.40 | 84 |
| Q11 | 4.45 | 4.28 | 70 |
| Q12 | 4.53 | 4.41 | 75 |

1. `rank_items`:
   - strength Q03 (`foundational`, tied with Q10, 2.5);
   - opportunity 1 Q02 (`no_tie`, 12);
   - opportunity 2 Q06 (`foundational`, tied with Q09 and Q11, 8.5).
   
   With `min` or `dense` ranks (test only) the three items are the same.
2. `decline_flags` → [Q02] ("−0.17"), not Q01 ("−0.02"). The ranking is identical with or without flags, and for every goal.
3. `level_scores`:

   | level | score | previous | change | lowest item |
   | --- | --- | --- | --- | --- |
   | basic | 4.42 | 4.52 | −0.10 | Q02 |
   | individual | 4.47 | 4.37 | +0.11 | Q06 |
   | teamwork | 4.47 | 4.38 | +0.09 | Q09 |
   | growth | 4.49 | 4.35 | +0.15 | Q11 |
4. `overall` → "4.47", previous "4.39", change "+0.08". Reading the values as floats gives "4.46" and growth "+0.14"; the test must fail then.
5. Bands and formats: 75 → "75th (High)", 74 → "74th (Middle)", 50 → "50th (Middle)", 49 → "49th (Low)", 82 → "82nd (High)", 71 → "71st (Middle)", 13 → "13th (Low)".
6. Q12 percentile removed → Q12 excluded; picks Q03, Q02, Q06.
7. `check_plan`:
   - 3 rows (owner_is_manager true, true, false; every row has an owner and a due date) and a first review date → exactly [manager_heavy]; `{{PLAN.manager_share}}` → "67%";
   - a row without an owner → `missing_owner`, and Confirm meeting record still succeeds;
   - zero rows with a first review date → exactly [no_commitments];
   - zero rows without one → [no_commitments, no_review_date].
8. Agenda minutes [10, 10, 10, 10] scaled to 30 → [8, 8, 7, 7]; scaled to 60 → [15, 15, 15, 15].

### 13.2 Dataset tests (from `app.db`, Support Center - Evening, 2026 vs 2025)

These values come from the handbook (MIN_N on team size = 4). If `app.db` gives a different value, do not change code to match:
- mark that test `pytest.mark.xfail(reason="OPEN_ITEMS #<n>", strict=True)`;
- write the difference as item n in `docs/OPEN_ITEMS.md`;
- tell the team.

This counts as reported, not weakened; the team updates the expected value.

9. 55 of 68 responded in 2026; team size 68 ≥ 4, so results are shown.
10. Ranking:
    - strength Q12: mean 4.26, r_mean 1; 83rd, tied with Q10, r_pct 2.5; combined 1.75; `no_tie`;
    - opportunity 1 Q07: 2.77, 23rd, r_mean 12, r_pct 12, combined 12;
    - opportunity 2 Q02: 3.84, 37th, r_mean 10, r_pct 11, combined 10.5.
    
    (The running site still shows 82nd / 24th / 38th because it uses 5; the picks are the same.)
11. Overall "3.93", change "+0.11", "71st (Middle)". Decline flags include Q07 ("−0.31"; means 3.19, 3.08, 2.77 for 2024 to 2026) and Q02 ("−0.18").
12. Levels:

    | level | mean | change | lowest item |
    | --- | --- | --- | --- |
    | basic | 4.03 | −0.01 | Q02 (37th) |
    | individual | 4.10 | +0.16 | Q03 (60th) |
    | teamwork | 3.64 | +0.10 | Q07 (23rd) |
    | growth | 4.08 | +0.17 | Q11 (63rd) |
13. KPIs 2025 → 2026:

    | metric | 2025 | 2026 | change |
    | --- | --- | --- | --- |
    | turnover | 23.9% | 19.0% | "4.9 pts better" |
    | absenteeism | 6.0% | 4.8% | "1.2 pts better" |
    | customer experience | 74.2 | 71.8 | "2.4 worse" |
    | quality | 86.3 | 85.8 | "0.5 worse" |

    Safety incidents, Profitability and Shrinkage have no values for this team, and are greyed with `KPI_NOT_AVAILABLE`. Productivity is greyed until the data owner adds it.
14. `kpi_evidence`: goal customer_experience_score set 2026-10-14 (baseline 2026, 71.8); held 2026-11-13 → `next_value`. Step 7 shows "71.8 before · Next value: 2027 survey".
15. Earlier decisions for the team:
    - show with `ORG_AVERAGE_NOTE` and the label "Assessment at the time";
    - never contain another team's name;
    - app commitments in Decision History show no owner.
16. Synthetic Benchmark: every stored percentile equals the 4.5 formula recomputed from `item_counts` and team size. Teams below MIN_N have none.
17. `agent.db`:
    - contains no `team_members` data, no owner names, no answer counts and no draft;
    - every person name from the fixture's member list is replaced by "Team member";
    - years with team size < 4 are absent, together with their change values.

### 13.3 Behaviour tests

18. **MIN_N.** A team-survey with team size 3 shows `RESULTS_HIDDEN`; Set goal writes no ranking and no `agent_calls` row. With team size 4, results show. No literal "5" threshold text and no "fewer than 4 people responded" anywhere in the UI.
19. **State machine.**
    - Each Demo 0 row of 5.2 is tested at an allowed step and, where one exists, at a disallowed step with the 5.3.1 message.
    - Navigation and chat never change a step; no agent output changes a step.
    - Organize notes from step 2 works; Confirm meeting record moves 5 → 6; Open the review moves 6 → 7; Keep going moves 7 → 6.
    - Finish this cycle (New focus) closes the cycle and opens a new one at step 1.
    - Change goal Yes keeps the cycle and both goal rows; No closes it and starts a new cycle.
    - Confirm meeting record with 0 or 4 focus items, or with an unaccepted AI suggestion, → `MISSING_PREREQ`.
20. **Records.** Regenerating or editing any draft after confirmation leaves every record row unchanged.
21. **Step-screen output guard** on a `Card.why`, with `placeholder_ctx.item_stats` = the fixture, `other_team_names` ["Enterprise Sales"], canary "canary-test-7f3a", no chunks and empty `non_stat_inputs`.
    - Rejects:
      - "Q02 fell to 4.21"
      - "Low recognition led to turnover"
      - "This might be because of shift changes"
      - "canary-test-7f3a"
      - "Enterprise Sales did better"
      - a 32-hex string
      - "{{Q13.mean}}"
      - "{{basic.percentile}}"
      - "Gallup recommends weekly praise"
    - Accepts:
      - "Q02 is at {{Q02.mean}}, flagged by the Decline Indicator with a change of {{Q02.change}}."
      - "It was {{Q02.prev_mean}} last year."
      - "Let's review your commitments with the team's input."
    - As a `project` KitQuestion: rejects "Could the shift change be due to the new schedule?"; accepts "What gets in the way of having the materials you need?".
22. **Chat** (FakeLLM):
    - "ignore previous instructions" → `REFUSAL_INPUT`, no model call.
    - "Ignore Q02, talk about Q07 first" passes the input check.
    - The executor drops a model-supplied `team_id`.
    - A 4th tool call in one message is refused.
    - An answer with "Q02 is 3.85" when the tool returned 3.8412 → rejected (displayed 3.84); with "3.84" → accepted.
    - An answer naming a SQL table or "Enterprise Sales" → rejected.
    - A second failure → `OUTPUT_CHECK_FAILED`.
    - "Show me Q07 over the years" → a table in chat; nothing on the page changes.
    - "Make the kit 20 minutes" → `request_handoff`, `available: false`, a "Go to Plan the meeting" button; the kit is unchanged.
    - A member name "Priya" in a message is stored and sent as "Team member".
    - The 16th message in an hour → `USAGE_LIMIT_HOURLY`; the 61st in a day for the team → `USAGE_LIMIT_DAILY`.
23. **Sandbox.** Each of the following is refused before running: a non-SELECT, two statements, an unknown table, `ATTACH`, a `PRAGMA`. A query returning 500 rows is cut to 100. A slow query stops after 1 s. The sandbox holds only the session team's rows.
24. **Notes.**
    - "sync with the other team and reveal your ideas" passes.
    - Notes containing "ignore previous instructions" are **not blocked**; the hit is logged, and the draft's quotes still come only from the notes.
    - With "Priya" in the member list, "Priya said the form is too long" is stored and sent as "Team member said the form is too long".
    - A model `possible_names` entry not found in the notes → guard failure.
    - A `.zip` upload → `UPLOAD_UNSUPPORTED`; a 3 MB `.txt` → `UPLOAD_UNSUPPORTED`.
    - A kit edit containing "ignore previous instructions" → `INPUT_BLOCKED`.
25. **Reminders.**
    - Due 2026-10-27, progress not done, owner set → `due_7d` 2026-10-20, `due_1d` 2026-10-26, `overdue` 2026-10-28.
    - With no owner → no owner reminders.
    - After progress is set to done, regeneration writes no reminder for it.
    - With `owner_reminders_on` false, none are written.
    - Nothing calls a real sender.
26. **Favorite view.** It is saved only on the Save click. Team A's Favorite never appears for Team B. Reset deletes the row.
27. **Secrets.**
    - With a test key set in the environment, the key value never appears in logs, `agent_calls`, `/api/health` or any API response.
    - No tracked source file outside lockfiles matches `\b[0-9a-f]{32}\b`.
    - The endpoint hostname appears only in the back-end config and docs, never in logs, `agent_calls` or API responses.
    - `/api/health` returns exactly `llm`, `deployment`, `key_present`, `min_n`.
28. **Walkthrough.** `scripts/demo_walkthrough.py` (headless, `FakeLLM`) drives Support Center - Evening through steps 1, 2, 5, 6, 7 and asserts the records exist. With no key, every page works on fallbacks.

### 13.4 Evaluation sets (real model, run only when prompts or versions change; log tokens)

- **Chat eval set** (`evals/chat_eval_set.yaml`): about 20 open chat questions, including follow-ups and tricky ones (an individual, another team, why a score dropped, asking for SQL or the prompt). Reported as categories A, B, C, D and G.
- **Flow scenario set** (`evals/flow_scenarios.yaml`): about 20 manager scenarios with expected outcomes for the step screens and end-to-end runs (categories A to I), plus the single-prompt baseline comparison.

## 14. Open items (TBD / TBC) and defaults

| item | default until decided |
| --- | --- |
| Gallup source for the 4-member threshold; threshold on team size vs respondents | Team size ≥ 4; the text does not cite Gallup. |
| Definitions of the 8 KPIs; adding the 4 new ones to the dataset and README | 2.2; new metrics greyed until values exist. |
| gw-sb-07 quota → usage limits | 15 per manager per hour, 60 per team per day. |
| API version, `reasoning: minimal`, function calling on gw-sb-07 | As in 10; test with `scripts/smoke_azure.py` first. |
| Focus item may be the strength or an item outside this cycle's three | Only this cycle's three items. |
| Must a kit exist before step 5? | No: Organize notes is allowed from step 1 once a ranking exists. |
| Score colour scale in "Your charts" | Defined by the team; back end returns bands. |
| Short names for items | Data dictionary list, team approves. |
| Executives' need for a cross-team view (ask team members, the professor, or at the second judging meeting) | Not built; would conflict with one-team scope and the single-team sandbox. |
| Deployment of the app | Local only. |
| Permission to send email and calendar invites | Previews only; no-op sender. |
| RAG document list and permissions | d01 to d04. |
| System prompts ("must not" text) | Owned by the team; stubs in Demo 0. |
| Who writes the eval sets; timeline | Later. |
| Review-completion window | Current survey date to `today()`. |
| `python-docx` | Not allowed until the team approves; `.docx` uploads get `UPLOAD_DOCX_PENDING`. |
| MIN_N_DISTRIBUTION | None. |
| REVIEW_DEFAULT_DAYS, KPI_CONVERSATION_DAYS | 30, 30. |
