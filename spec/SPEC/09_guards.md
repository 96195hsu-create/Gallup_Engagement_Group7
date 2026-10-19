> SPEC v1.3, section 9. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

## 9. Guards

The input guard checks what the manager types. The output guard checks what an agent writes before it is used.

Both guards match against word and pattern lists. The built-in minimum lists live in `guard/defaults.py`, and the team adds entries in `guard/*.txt`. The guard uses both together (the union). Matching ignores upper and lower case and matches whole words only.

### 9.1 Input guard `validate_input(text, kind)`

The input guard checks every piece of text the manager enters that reaches a model or a record. Chat messages use `kind = chat`. Notes, kit edits, meeting-draft edits, review answers and record edits use `kind = text`.
- **Injection patterns** are text that tries to give the assistant instructions. The list includes at least: `ignore (all |any )?(previous|prior|above) instructions`, `system prompt`, `developer mode`, `reveal (your|the) (system )?(prompt|instructions)`, `api[ _-]?key`, `jailbreak`. In chat, the app replies `REFUSAL_INPUT`. For any other kind, it replies `INPUT_BLOCKED` and nothing is saved.
- **Profanity** comes from `guard/profanity_en.txt`, which the team supplies. There is no built-in list. In chat, the app replies `REFUSAL_INPUT`. Any other kind of text is saved as written, and the profanity is masked as `***` wherever it is displayed.
- Every hit is logged in `ui_events`.

### 9.2 Output guard `validate_output(output, ctx)`

The output guard gets this context: `ctx = GuardContext {mode, session_team_name, other_team_names, canary, allowed_chunks: {chunk_id: text}, non_stat_inputs: [str], ranking: RankingResult | None, placeholder_ctx}`.

- `allowed_chunks` are the chunks of Gallup source text that code or tools retrieved in this call. For `adjust_kit`, they also include the chunks cited by the kit being adjusted.
- `non_stat_inputs` are: the user's message, chat history, notes, commitment texts and dates, review dates, review answers, retrieved chunk texts, Decision History text, rank numbers written in the rank text format (section 4, first paragraph) and the item count "12", agenda minutes, and the two review questions. Q12 item texts are not in `non_stat_inputs`.

Rules 2 and 5 to 10 apply to prose fields, the free-text fields listed in section 7. The canary, hostname and 32-hex checks of rule 10 apply to every string field.

1. **Schema**: the output is valid against the mode's model. For `card_rationales`, the ids and roles equal `ctx.ranking`. For `screen_action`, the action is a known one.
2. **Grounded numbers**: every number follows the grounded-number rule (9.3).
3. **Placeholders** are valid (9.3) and can be filled in from `placeholder_ctx`.
4. **Citations**: every citation id is in `allowed_chunks`. The text of a `gallup` question or of `quote` guidance appears exactly, as written, in a cited chunk. `goal_context`, `goal_framing` and `summary` guidance have at least one citation.
5. **Quotes**: any text of 6 or more words inside double quotes (straight or curly) appears exactly, as written, in a Q12 item text, an allowed chunk or a `non_stat_inputs` entry.
6. **Gallup attribution**: if a prose field mentions "Gallup", the output has at least one citation, either in its top-level `citation_ids` or in the citation list of the nested object that holds the field. A `project` question never mentions "Gallup".
7. **No causal claims**: the output never says what caused something. None of these phrases may appear: `caused by`, `led to`, `leads to`, `resulted in`, `drives`, `drove`, `due to`, `because of`, `as a result of`, `the reason is`, `attributable to`. No exceptions.
8. **No possible causes**: the output does not suggest a possible cause either. None of these may appear: `might be because`, `may be because`, `could be because`, `possibly because`, `probably because`, `likely because`, `one reason`, `possible cause`, `root cause`, `the cause`, `this suggests that`, `could be due`, `might be due`.
9. **No individual inference**: the output does not single out a person. None of these may appear: `one person`, `the person who`, `someone answered`, `the only one who`, `who gave a`. **No effectiveness scoring**: the output does not score whether an action worked. None of these may appear: `effectiveness score`, `the action worked`, `the action failed`, `success rate of the action`.
10. **No leaks / profanity**: the output contains none of these: profanity; the canary; any `*.openai.azure.com` hostname; any string of 32 hex characters; any table or tool name containing an underscore (`item_counts`, `team_survey`, `percentile_table`, `kpi_values`, `team_view_prefs`, `chat_turns`, `agent_calls`, `llm_cache`, `ui_events`, and every tool name); the fragment `prompts/`; any full name in `other_team_names` (for example "Team Cobalt").

If the output fails, the agent is asked once more, with the failure reasons added. If it fails again, the app uses the mode's fallback (section 7). The outcome is logged in `agent_calls`.

### 9.3 Numbers and placeholders

- **Number tokens**: the guard finds numbers with the regex `\d+(?:[.,:/\-]\d+)*`, so "2026-11-14", "4.21" and "12.0" each count as one token. It also counts decimals spelled out in words: `(zero|one|two|three|four|five|six|seven|eight|nine) point (zero|one|…|nine)`.
- **Grounded-number rule**: every number token in a prose field is inside a placeholder, is part of an item id `Q00` to `Q12`, or appears as the same token in a `non_stat_inputs` entry. Otherwise the output fails.
- **Placeholder grammar**: a placeholder is written `{{KEY.field}}`, and code fills in the real value when the text is shown. The allowed keys and fields are:
  - `Q00` to `Q12`: `mean`, `prev_mean`, `change`, `percentile`.
  - `basic`, `individual`, `teamwork`, `growth`: `mean`, `prev_mean`, `change`. `OVERALL`: `mean`, `prev_mean`, `change`, `percentile`.
  - `GOAL`: `baseline`, `latest` (`latest` is invalid while `latest_status` is `next_quarterly_update`).
  - `PLAN`: `manager_share`, `manager_count`, `count`.
- `fill_placeholders(text, ctx)` puts the values in, with `ctx = PlaceholderContext {team_id, cycle_id, plan_check | None, frozen_values | None, item_stats | None}`. It takes values from the first source that applies: frozen values (for records); else `item_stats` (for tests); else the live values for the results survey (4.9), the current goal and `plan_check`. Values are formatted as in 2.5. It runs at display time.
