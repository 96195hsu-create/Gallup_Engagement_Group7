# Unit tests and SPEC 13 coverage, 2026-11-13

Evaluation v5.1, section 3.1 ("Calculation tools and ranking": SPEC 13.1–13.2 unit tests and their pass rate) and
section 3.8 (FakeLLM tests on every commit). Branch `eval-automated-tests`, data v3.5, `LLM_MODE` fake (no model call).

## Pass rate

| run | command | result |
| --- | --- | --- |
| Whole back end | `cd backend && uv run pytest -q` | **405 passed**, 0 failed, 0 skipped, 0 xfail |
| Files that hold the SPEC 13.1–13.2 tests | `uv run pytest -q tests/test_tools_spec13.py tests/test_dataset_13_2.py tests/test_databases.py tests/test_plan_tools.py tests/test_coach.py tests/test_tools_more.py` | **84 passed** |
| Every commit (3.8) | `.github/workflows/test.yml`: `uv run pytest -q` with `LLM_MODE=fake` on every push and pull request | runs in CI; never calls the model |

Notes:
- CI has no `data/raw/`, so every test that needs the built database (all of 13.2 and the API tests) skips itself
  there (`tests/conftest.py`, `built_db`). The 13.2 pass rate therefore comes from a local run with the dataset, as above.
- No test is marked `xfail` or `skip` in the code.

## Coverage: which test checks each SPEC 13 item

Status: **covered** = the test checks what SPEC says; **partial** = a test exists but checks less, or other values;
**none** = no test. Mapped by reading the tests on 2026-11-13; a second person should check this table.

### 13.1 Pure-function tests (#1–8)

| # | check | test | status |
| --- | --- | --- | --- |
| 1 | ranking: Q03 strength (foundational, tied Q10), Q02, Q06; same picks with min / dense | `test_tools_spec13.py::test_1_ranking`, `::test_1_sensitivity` | covered |
| 2 | Decline flags [Q02] "−0.17", not Q01 | `test_tools_spec13.py::test_2_decline` | covered |
| 2 | ranking the same with and without flags, for every goal | `test_tools_spec13.py::test_2_ranking_ignores_goal_and_decline` | partial: every goal, but never with vs without flags |
| 3 | level scores | `test_tools_spec13.py::test_3_levels` | covered |
| 4 | overall "4.47", "4.39", "+0.08" | `test_tools_spec13.py::test_4_overall` | covered |
| 4 | reading as floats must fail | none | none |
| 5 | percentile formats | `test_tools_spec13.py::test_5_percentile_format` | partial: tests 81 and 72 instead of 82 and 71 |
| 6 | Q12 percentile removed → excluded | `test_tools_spec13.py::test_6_excluded` | covered |
| 7 | `check_plan` four cases, "67%" | `test_plan_tools.py::test_plan_check_spec_cases`, `test_state_machine.py::test_confirm_meeting_with_a_missing_owner_is_not_blocked` | covered ("67%" computed in the test, placeholder not rendered) |
| 8 | agenda [10,10,10,10] → 30 and 60 | `test_tools_more.py::test_16_agenda_minutes`, `test_coach.py::test_spec_agenda_examples` | covered |

### 13.2 Dataset tests (#9–17), Support Center - Evening

| # | check | test | status |
| --- | --- | --- | --- |
| 9 | 55 of 68, shown | `test_dataset_13_2.py::test_9_team_size_shows_results` | covered |
| 10 | Q12 / Q07 / Q02 with means, ranks, combined | `test_dataset_13_2.py::test_10_ranking` | partial: item ids and percentiles only |
| 11 | overall "3.93", "+0.11", "71st (Middle)" | `test_dataset_13_2.py::test_11_overall` | covered |
| 11 | Decline Q07 "−0.31" (3.19, 3.08, 2.77) and Q02 "−0.18" | `test_dataset_13_2.py::test_11_overall` | partial: membership only |
| 12 | levels table | none | none |
| 13 | KPI changes (4 metrics) | `test_api_flow.py::test_scores_kpi_change_and_verdict` | partial: turnover and customer experience only |
| 13 | Safety, Profitability, Shrinkage greyed | `test_api_flow.py::test_goal_selector_greys_metrics_without_data` | partial: Shrinkage only |
| 13 | Productivity greyed until the data owner adds it | `test_api_flow.py::test_goal_selector_greys_metrics_without_data` | **conflict**: the test asserts Productivity is available (data v3.5 has values) |
| 14 | `kpi_evidence` next value; step 7 "71.8 before · Next value: 2027 survey" | `test_plan_tools.py::test_kpi_evidence_next_value_for_the_demo`, `test_api_flow.py::test_next_value_names_the_next_survey` | partial: "71.8 before" not checked |
| 15 | Decision History: `ORG_AVERAGE_NOTE`, "Assessment at the time", no other team's name | none | none |
| 15 | app commitments show no owner | `test_plan_followup.py::test_confirmed_review_and_history_return_saved_answers` | covered |
| 16 | Synthetic Benchmark formula; none below MIN_N | `test_databases.py::test_16_synthetic_benchmark` | covered |
| 17 | `agent.db`: no members, owners, counts, drafts; names replaced; small years absent | `test_databases.py::test_17_agent_db`, `test_chat_sandbox.py::test_years_below_min_n_are_removed_with_their_changes` | covered |

### 13.3 Behaviour tests (#18–28), for the report's "feature and unit tests" line

| # | gaps (everything else in the item is covered) |
| --- | --- |
| 18 | No check that the UI has no "5" threshold text or "fewer than 4 people responded" |
| 19 | Only part of the SPEC 5.2 action table is tested at allowed and disallowed steps; "no agent output changes a step" and the first Confirm meeting record step change are not asserted |
| 20 | **none**: no test that regenerating or editing a draft after confirmation leaves every record row unchanged |
| 21 | Uses "Team Cobalt" instead of "Enterprise Sales"; "It was {{Q02.prev_mean}} last year." not tested |
| 22 | "Ignore Q02, talk about Q07 first" runs only against a stub guard; "kit unchanged" after "Make the kit 20 minutes" not asserted; no end-to-end table reply |
| 23 | Timeout tested at 0.05 s, not the 1 s setting |
| 24 | **Notes injection hit is logged: none.** **Kit edit with "ignore previous instructions" → `INPUT_BLOCKED`: only the guard function is tested, never through the kit edit, the state machine or the API** (red-team finding: the check is not wired there). "Priya" in notes not tested; `.zip` and 3 MB inputs replaced by other files |
| 25 | covered |
| 26 | covered |
| 27 | The key check is empty in practice: `conftest.py` removes the key, and no test sets a test key. No scan of tracked files for 32-hex strings. `/api/health` key set not asserted exactly |
| 28 | **Now covered** by `scripts/demo_walkthrough.py` and `test_demo_walkthrough.py` (this branch) |

## What this means

- The calculation and ranking code (13.1) passes, and the course case gives the same picks under all three rank
  methods. Two checks SPEC asks for are missing (#4 floats, #5 exact values).
- 13.2 passes but several tests check only part of the expected values (#10, #11, #13, #14); #12 and #15 have no test.
- The largest gap is #24: the input guard for kit edits, meeting-draft edits and review answers is tested only as a
  function, which is how it passed while not being connected in the app.
- Per AGENTS.md rule 14, these gaps are reported here and not fixed on this branch; new tests for them are a separate
  change (and #24 needs a code fix first).
