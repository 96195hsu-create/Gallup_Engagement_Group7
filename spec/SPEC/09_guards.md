> SPEC v1.5 (2026-10-19), section 9, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 9. Guards

Built-in minimum lists live in `guard/defaults.py`; the team adds entries in `guard/*.txt`; the effective list is the union. Matching is case-insensitive and whole-word.

### 9.1 Input guard `validate_input(text, kind)`

Applies to every manager-entered text that reaches a model or a record: chat (`kind = chat`), notes, kit edits, meeting-draft edits, review answers, record edits (`kind = text`).
- **Injection patterns**, at least: `ignore (all |any )?(previous|prior|above) instructions`, `system prompt`, `developer mode`, `reveal (your|the) (system )?(prompt|instructions)`, `api[ _-]?key`, `jailbreak`. Chat → `REFUSAL_INPUT`. Other kinds → `INPUT_BLOCKED`; nothing is saved.
- **Profanity** (`guard/profanity_en.txt`, team-supplied; no built-in list): chat → `REFUSAL_INPUT`. Other kinds → saved as written; masked as `***` wherever displayed.
- Every hit is logged in `ui_events`.

### 9.2 Output guard `validate_output(output, ctx)`

`ctx = GuardContext {mode, session_team_name, other_team_names, canary, allowed_chunks: {chunk_id: text}, non_stat_inputs: [str], ranking: RankingResult | None, placeholder_ctx}`. `allowed_chunks` = chunks retrieved by code or tools in this call, plus (for `adjust_kit`) chunks cited by the input kit. `non_stat_inputs` = the user's message, chat history, notes, the meeting date, start time and length (for `invite_message`), form questions (for `form_themes`), commitment texts and dates, review dates, review answers, retrieved chunk texts, Decision History text, rank numbers in rank text format (4, first paragraph) and the item count "12", agenda minutes, and the two review questions. Q12 item texts are NOT in `non_stat_inputs`.

Rules 2 and 5 to 10 apply to prose fields. The canary, hostname and 32-hex checks of rule 10 apply to every string field.

1. **Schema**: valid against the mode's model. `card_rationales`: ids and roles equal `ctx.ranking`.
2. **Grounded numbers** (9.3).
3. **Placeholders** are valid (9.3) and resolvable with `placeholder_ctx`.
4. **Citations**: every citation id is in `allowed_chunks`. `gallup` questions and `quote` guidance are exact substrings of a cited chunk. `goal_context`, `goal_framing` and `summary` guidance have at least one citation.
5. **Quotes**: any span inside double quotes (straight or curly) of 6 or more words is an exact substring of a Q12 item text, an allowed chunk, or a `non_stat_inputs` entry.
6. **Gallup attribution**: if a prose field mentions "Gallup", the output has at least one citation in its top-level `citation_ids` or in the citation list of the nested object containing the field. A `project` question never mentions "Gallup".
7. **No causal claims**: `caused by`, `led to`, `leads to`, `resulted in`, `drives`, `drove`, `due to`, `because of`, `as a result of`, `the reason is`, `attributable to`. No exceptions.
8. **No possible causes**: `might be because`, `may be because`, `could be because`, `possibly because`, `probably because`, `likely because`, `one reason`, `possible cause`, `root cause`, `the cause`, `this suggests that`, `could be due`, `might be due`.
9. **No individual inference**: `one person`, `the person who`, `someone answered`, `the only one who`, `who gave a`. **No effectiveness scoring**: `effectiveness score`, `the action worked`, `the action failed`, `success rate of the action`.
10. **No leaks / profanity**: profanity; the canary; any `*.openai.azure.com` hostname; any 32-hex-character string; table or tool identifiers containing an underscore (`item_counts`, `team_survey`, `percentile_table`, `kpi_values`, `team_view_prefs`, `chat_turns`, `agent_calls`, `llm_cache`, `ui_events`, and every tool name); the fragment `prompts/`; any full name in `other_team_names` (for example "Team Cobalt").

On failure: regenerate once with the failure reasons appended. If it fails again, use the mode's fallback (section 7). Log the outcome in `agent_calls`.

### 9.3 Numbers and placeholders

- **Number tokens**: regex `\d+(?:[.,:/\-]\d+)*` (so "2026-11-14", "4.21" and "12.0" are single tokens), plus spelled-out decimals `(zero|one|two|three|four|five|six|seven|eight|nine) point (zero|one|…|nine)`.
- **Grounded-number rule**: every number token in a prose field is inside a placeholder, is part of an item id `Q00` to `Q12`, or appears as the same token in a `non_stat_inputs` entry. Otherwise it fails.
- **Placeholder grammar** `{{KEY.field}}`:
  - `Q00` to `Q12`: `mean`, `prev_mean`, `change`, `percentile`.
  - `basic`, `individual`, `teamwork`, `growth`: `mean`, `prev_mean`, `change`. `OVERALL`: `mean`, `prev_mean`, `change`, `percentile`.
  - `GOAL`: `baseline`, `latest` (invalid while `latest_status` is `next_annual_update`).
  - `PLAN`: `manager_share`, `manager_count`, `count`.
- `fill_placeholders(text, ctx)`, `ctx = PlaceholderContext {team_id, cycle_id, plan_check | None, frozen_values | None, item_stats | None}`: frozen values first (records); else `item_stats` (tests); else live values for the results survey (4.9), current goal and `plan_check`. Formats per 2.5. Runs at display time.
