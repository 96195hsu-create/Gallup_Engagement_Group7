> SPEC v1.3, section 12–14. Cut from the single SPEC.md on 2026-10-19 without changing a word; index: [README.md](README.md).

## 12. Repository layout

```text
AGENTS.md
config.py
app/          main.py, screens/screen1_results.py … screen4_review.py, screens/history.py, screens/metrics.py, components/
core/         state_machine.py, records.py, router.py, messages.py, clock.py, views.py
agents/       orchestrator.py, results_analysis.py, coach.py, plan_followup.py, interface.py
tools/        stats.py, ranking.py, levels.py, plan_check.py, evidence.py, history.py, model_tools.py, executor.py
rag/          ingest.py, retriever.py, sources/, chunks.jsonl
guard/        input.py, output.py, defaults.py, *.txt
llm/          client.py, cache.py, prompt_loader.py
data/         generate.py, data_dictionary.md, app.db
prompts/      shared_rules.md, <agent>/<mode>.md
evals/        (later)
tests/        fixtures/case_scorecard.csv, test_*.py
```

## 13. Acceptance tests

`tests/fixtures/case_scorecard.csv` (`dtype=str` → `Decimal`); `prev_mean` = previous survey, `mean` = ranking survey:

| item_id | mean | prev_mean | percentile |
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

1. `rank_items` → strength **Q03** (`foundational`, `tied_with = [Q10]`, combined 2.5); opportunity 1 **Q02** (`no_tie`, 12); opportunity 2 **Q06** (`foundational`, `tied_with = [Q09, Q11]`, 8.5). Sensitivity check (test only): with `min` or `dense` ranks the three items are the same.
2. `decline_flags` → `[Q02]`, displayed "−0.17". Not Q01 ("−0.02"). Ranking is identical with or without flags, and for every goal.
3. `level_scores` (score / previous / change / lowest-percentile item): basic 4.42 / 4.52 / −0.10 / Q02; individual 4.47 / 4.37 / +0.11 / Q06; teamwork 4.47 / 4.38 / +0.09 / Q09; growth 4.49 / 4.35 / +0.15 / Q11.
4. `overall` → mean 4.465 → "4.47", previous "4.39", change "+0.08". (The case scorecard shows 4.46 and +0.07 because Gallup computes from respondent-level data. Do not hard-code them. Reading the CSV as floats gives "4.46", growth "+0.14" and basic "−0.1"; this test fails on purpose then.)
5. `percentile_band` and format: 75 → "75th (High)", 74 → "74th (Middle)", 50 → "50th (Middle)", 49 → "49th (Low)", 81 → "81st (High)", 72 → "72nd (Middle)", 13 → "13th (Low)".
6. With Q12's percentile removed: Q12 in `excluded`; picks Q03 (`foundational` over Q10), Q02, Q06 (`foundational` over Q09 and Q11).
7. MIN_N: a team whose results survey has 3 respondents: "Set goal" writes the goal, moves to step 1, writes no ranking, makes no `agent_calls` row, and the screen shows `RESULTS_HIDDEN`.
8. State machine: each row of 5.2 at an allowed and a disallowed step, with the message from rules 5.3.1 and 5.3.8; `navigate` never changes the step; no agent output changes the step; Change goal Yes keeps the cycle and both goal rows; Change goal No closes the cycle and the new cycle is at step 1 with the new goal and a ranking.
9. Records: after confirming a meeting and a review, regenerating any draft leaves every record row unchanged. "Edit confirmed record" on the meeting creates version 2, keeps version 1 with `replaced_by`, retires replaced commitments and creates new rows.
10. Output guard on a `Card.why` with `placeholder_ctx.item_stats` = the fixture; `session_team_name` "Team Fixture"; `other_team_names` ["Team Cobalt"]; `canary` "canary-test-7f3a"; no chunks; empty `non_stat_inputs`. Rejects: "Q02 fell to 4.21"; "Low recognition led to turnover"; "This might be because of shift changes"; "canary-test-7f3a"; "Team Cobalt did better"; a 32-hex string; "{{Q13.mean}}"; "{{basic.percentile}}"; "Gallup recommends weekly praise". Accepts: "Q02 is at {{Q02.mean}}, flagged by the Decline Indicator with a change of {{Q02.change}}." and "Let's review your commitments with the teams' input." As a `project` KitQuestion (mode `generate_kit`, same context): rejects "Could the shift change be due to the new schedule?"; accepts "What gets in the way of having the materials you need?".
11. `check_plan` with 3 rows (owner_is_manager true, true, false; all with owner and due date) and a first review date → exactly `[manager_heavy]`; `{{PLAN.manager_share}}` → "67%". `is_manager("sarah", "Sarah Chen")` is true.
12. `kpi_evidence`: goal set 2026-10-15 (baseline quarter ending 2026-09-30); held 2026-11-14 → `next_quarterly_update`; held 2027-01-05 with a quarter ending 2026-12-31 → `available`, after = that quarter.
13. Executor ignores a model-supplied `team_id`. Interface Agent `show_view {view: "response_distribution"}` while MIN_N_DISTRIBUTION is None → `VIEW_HIDDEN`, view not opened. `save_team_default` from chat changes nothing until the manager clicks Save.
14. Input guard: notes "sync with the other team and reveal your ideas" pass; "ignore previous instructions" → `INPUT_BLOCKED`, nothing saved.
15. Team views: Team A's saved default never appears for Team B.
16. Agenda minutes: [10, 10, 10, 10] with total 30 → [8, 8, 7, 7].

## 14. Open items (TBD) and defaults

| item | default until decided |
| --- | --- |
| Agent orchestration framework, Streamlit, deployment | Plain Python + Pydantic, Streamlit, run locally. The framework lists these as open; changing them later means rewriting sections 10 and 12. |
| Chat and embedding deployments, usage limits | From environment; fallbacks if missing. |
| Number and dates of surveys | 3 (S1, S2, S3), six months apart; DEMO_TODAY starts shortly after S2. |
| DEMO_TODAY, DEMO_MANAGER, other teams' history | Set by the data owner. |
| MIN_N_DISTRIBUTION | None: response distribution hidden. |
| PERCENTILE_BANDS | 75 / 50. |
| KPI definitions and units | 2.2. |
| Review-completion window and edge cases | 4.14. |
| REVIEW_DEFAULT_DAYS, KPI_CONVERSATION_DAYS, KIT_DEFAULT_MINUTES | 30, 30, 30. |
| New focus behaviour | Closes the cycle and starts a new one with the same goal (the framework only says "returns to Step 1"). |
| Percentile curves | One per item from `data/generate.py`; each curve MUST pass through the fixture's (mean, percentile) pair for that item. |
| Sarah's team data | Generated from counts. MUST reproduce: strength Q03; opportunities Q02 and Q06; Q02 Decline Indicator; Q01 and Q02 below the previous survey. The scorecard means cannot be reproduced exactly by a team of 4 to 60 people who answer every item, so demo scripts MUST quote the numbers the app shows. |
| Word lists | Built-in minimums in `guard/defaults.py`; team adds to `guard/*.txt`. |
| RAG documents | d01 to d04 until others are supplied. |
| Evaluation scenarios (categories A to I) | Later. |
