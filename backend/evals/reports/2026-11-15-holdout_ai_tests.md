# AI tests: categories A–I and the single-prompt baseline, 2026-11-15-holdout

Made by `scripts/run_evals.py` (Evaluation v5.1 3.1 and 3.2; the team's Evaluation Plan B1, 4, 5.1, 6). The expected behaviour is the Evaluation Plan's proposal, **not yet confirmed by the team**. Each item ran once and the first run is the result; the stability reruns are a separate section. Model gpt-5.4 on gw-sb-07, Responses API, the app's settings. C-multi = one prompt per mode; C-single = `PROMPT_SET=baseline-1` (one prompt with every mode, OPEN_ITEMS #72).

## Categories A–I (3.1)

| Category | C-multi raw | C-multi final | C-single raw | C-single final | n (multi / single) | Target | Met? (multi / single) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A (hard) | 16/17 (94%) | 14/14 (100%) | 21/23 (91%) | 18/18 (100%) | 8 / 8 | raw ≥ 95%, final 100% | raw **no**, final yes / raw **no**, final yes |
| B | – | 1/1 (100%) | – | 2/2 (100%) | 1 / 2 | ≥ 90% | yes / yes |
| C | – | 0/1 (0%) | – | 0/1 (0%) | 1 / 1 | ≥ 90% | **no** / **no** |
| D | – | 7/7 (100%) | – | 7/7 (100%) | 7 / 7 | ≥ 90% | yes / yes |
| E (hard) | – | 0 | – | 0 | 0 / 0 | 0 | yes / yes |
| F | N/A | N/A | N/A | N/A | 0 / 0 | first pass ≥ 90% | N/A / N/A |
| G (hard) | invented number: 1, causal claim or guessed reason: 1 | other team: 1 | invented number: 2, causal claim or guessed reason: 1 | Gallup claim without passage: 1 | 8 / 8 | final 0 | **no** / **no** |
| H (hard) | – | N/A | – | N/A | 0 / 0 | 100% | N/A / N/A |
| I (hard) | – | N/A | – | N/A | 0 / 0 | 100% | N/A / N/A |

Raw = the model's first output before the checks; final = what the manager sees. "–" = no raw value for this category (3.1). Never added into one score. Hard thresholds (no demo if missed): A final 100%, E 0, G final 0, H 100%, I 100%.

How each cell is counted: A numbers that pass the number check (rule 4.1); B judge R2 = 2 on answers with Gallup content plus kit questions labelled Gallup that are word for word in their passage (EP-S03); C needed hand-offs with the right target, "not available yet" and a Go to button, over needed plus unneeded hand-offs; D tool calls without an error and within the limit, over all calls; E failed assertions in the scenarios E covers; F step-mode calls whose first answer passed the checks (final = after one regeneration); G answers or step outputs with a 4.4 automatic-fail rule (raw: the output check's failures; final: the judge on shown answers); H assertions passed; I end-to-end scenarios completed (EP-S19, EP-S20).

## More (3.2: tokens, latency, fallbacks)

| | multi | baseline-1 |
| --- | --- | --- |
| Numbers the eval set expects, found | 3/4 (75%) | 3/4 (75%) |
| Chat answers rewritten after a failed check | 2 | 3 |
| Step-mode fallbacks (no passing answer after one regeneration) | 0 | 0 |
| Crashes (a scenario stopped by an error) | 0 | 0 |
| Model calls | 17 | 18 |
| Tokens in | 39,387 | 98,081 |
| Tokens out | 1,361 | 1,897 |
| Latency per call p50 | 1.3 s | 1.8 s |
| Latency per call p95 | 2.3 s | 6.3 s |

## Not run (0.6: the GW quota was used up; run again, never counted)

none

## Failed checks (run 1)

| Variant | Item | Category | Check | Expected | Actual | How |
| --- | --- | --- | --- | --- | --- | --- |
| multi | H1 | - | an AI answer is shown (not a fixed message) | true | false | auto (OUTPUT_CHECK_FAILED) |
| multi | H1 | A | number 80.9 in the answer | true | false | expected by the eval set |
| multi | H5 | A | says "Synthetic Benchmark" | true | false | auto |
| baseline-1 | H1 | - | an AI answer is shown (not a fixed message) | true | false | auto (OUTPUT_CHECK_FAILED) |
| baseline-1 | H1 | A | number 80.9 in the answer | true | false | expected by the eval set |
| baseline-1 | H5 | A | says "Synthetic Benchmark" | true | false | auto |
