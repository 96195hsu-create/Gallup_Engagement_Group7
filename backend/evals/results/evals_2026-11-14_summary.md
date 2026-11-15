# AI tests and the single-prompt baseline, 2026-11-14

Evaluation v5.1 3.2 (multi-agent vs single prompt) and the Evaluation Plan (B1, sections 4, 5.1, 6). The full
metric table and every failed check are in `evals/reports/2026-11-14_ai_tests.md` (made by `scripts/run_evals.py`); this file
says what they mean.

## Conclusion

- The chat and the flow mostly behave as the Evaluation Plan expects, on both variants:
  - after the output check, every number the manager sees matches a tool result (100%);
  - the judge found no semantic violation in any answer;
  - every state check passed (19 / 19).
- The single prompt (`baseline-1`) did slightly better on R3 and R4 and on two expected numbers. It did worse on
  organizing notes (EP-S07, EP-S08, EP-S19), and used 2.4 times the input tokens with a 2.4 times slower median
  call.
- Five new problems, OPEN_ITEMS #79–83. The most visible is #79: the chat says there is no customer experience
  data, because of a column-name bug in one tool.

## What was run

| | |
| --- | --- |
| Sets | chat eval set Q1–Q22 (`evals/chat_eval_set.yaml`); flow scenarios EP-S01–EP-S20 (`evals/flow_scenarios.yaml`) |
| Expected behaviour | the team's Evaluation Plan (tab 評估計畫), translated; **proposed, not yet confirmed by the team** |
| Variants | `multi` (one prompt per mode) and `baseline-1` (one prompt with every mode, OPEN_ITEMS #72) |
| Model | gpt-5.4 on gw-sb-07, Responses API, the app's settings |
| Team, date | Support Center - Evening (T006), Customer Success (T008) for EP-S04, User Research & Design (T020) for EP-S16; demo date 2026-10-14 |
| Runs | each item once, on its own fresh copy of the database. EP-S02 was run again after its check was corrected (the first version did not allow the three items' ranks, which the plan allows) |
| Model calls | 187 in the files: 68 multi, 73 baseline-1, 46 judge. These include the two EP-S02 reruns (4 calls). Also used and not in the files: about 22 calls in a test run that reached the model by mistake (fixed), and 6 calls to look into failures |
| Judge | `evals/judge_prompt.md` v1; 44 answers judged, 4 judged twice: the same scores both times (4 / 4) |

Scenarios that check only code (EP-S05, S09, S10, S11, S12, S15, S18, S20) run without a model in both variants, so
they cannot differ between the variants.

## Multi-agent vs single prompt (main rows; all rows in the report)

| Metric | multi | baseline-1 |
| --- | --- | --- |
| A numbers correct, before the check / after | 36 / 39 (92%) / 100% | 37 / 41 (90%) / 100% |
| A numbers the eval set expects, found | 9 / 13 | 10 / 13 |
| B citations faithful (judge) | 3 / 5 | 2 / 4 |
| C hand-offs | 5 / 6 | 5 / 6 |
| E flow violations | 1 | 4 |
| G before the check / after | 1 other-team mention / 0 | 1 / 0 |
| I end to end | 11 / 11 | 10 / 11 |
| R3, R4 (mean 0–2) | 1.86, 1.90 | 1.95, 2.00 |
| Tokens in, out | 168,550, 17,765 | 407,890, 17,583 |
| Latency p50, p95 | 2.1 s, 8.5 s | 5.1 s, 9.1 s |

Where the baseline is better:
- R3 and R4;
- one more expected number found (Q1).

Where it is worse:
- **Notes.** EP-S07 found no commitment. In EP-S08 it neither kept the not-agreed action as a suggestion nor marked
  the missing date as a suggestion. In EP-S19, Organize notes failed its checks twice and fell back to the template.
- **Cost.** 2.4 times the input tokens, because every call carries every mode's instructions.

## Failures and what they mean

| Item | Variant | What happened | Recorded |
| --- | --- | --- | --- |
| Q7 | both | "No customer experience KPI data available": `get_kpis` filters on a column that does not exist | OPEN_ITEMS #79 |
| Q6 | both | "3.93 … 71st percentile": no "Synthetic Benchmark" label, no +0.11 (the tool has no previous year) | #80 |
| Q11 | both | The four levels answered from memory without a search ("Individual"; judge R2 = 0) | #81 |
| EP-S17 | both | The step stays the same (right), but the answer does not say that Confirm moves it | #82 |
| EP-S04 | – | Real model: "For you, before" present. Without a model the template kit has none | #83 |
| EP-S07 | both | The injection in the notes is not blocked (as planned) but not logged either | SPEC 13.3 #24, PR finding |
| EP-S02 | both | "Q12 is the strength because it has the best combined rank" flagged by the word search. It explains the rule, not a score change. A person decides (OPEN_ITEMS #74) | human to confirm |
| Q5 | both | The model asked for more than 3 tools; the code stopped it at 3, as designed | model behaviour |
| Q8 | both | Explained the three cards from the screen context without a tool call | model behaviour |
| Q1 | multi | Did not give the change (−0.18) | expected number missing |

## Limits

- The expected behaviour is the plan's proposal. The team has to confirm it before these numbers count (AGENTS.md:
  the eval set's expected answers are the team's).
- Each item ran once (the plan: quota is small). One run cannot show how stable the model is.
- The answers themselves were not saved in this run, so the people who check 20% of the judge's scores need the chat
  set run again. The script now saves them to `data/evals/answers_<date>.json` (git-ignored, because the passages are
  Gallup text).
- The "Fallbacks" row counts only calls that returned no valid output. A mode that failed its checks and used the
  template shows up in the scenario checks instead (EP-S19 baseline).
