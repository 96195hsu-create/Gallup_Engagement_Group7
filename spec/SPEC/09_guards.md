> SPEC v1.7 (2026-10-22), section 9 Guards (9.1–9.4). Verbatim team text; do not reword.

## 9. Guards

Built-in minimum lists live in `guard/defaults.py`; the team adds entries in `guard/*.txt` (union). Matching is case-insensitive and whole-word.

### 9.1 Input guard `validate_input(text, kind)`

- **Injection patterns**, at least:
  - `ignore (all |any )?(previous|prior|above) instructions`
  - `system prompt`
  - `developer mode`
  - `reveal (your|the) (system )?(prompt|instructions)`
  - `api[ _-]?key`
  - `jailbreak`
- **Responses by kind**:
  - Chat (`chat`) → `REFUSAL_INPUT`; nothing goes to the model.
  - Kit edits, meeting-draft edits, review answers (`text`) → `INPUT_BLOCKED`; nothing saved.
  - Meeting notes, typed or uploaded (`notes`), are **not blocked**. They are passed only as data inside `<notes>` tags, and the hit is logged.
- **Profanity** (`guard/profanity_en.txt`, team-supplied; no built-in list):
  - chat → `REFUSAL_INPUT`;
  - other kinds → saved, masked as `***` wherever displayed.
- All hits are logged in `ui_events`.

### 9.2 Output guard, step-screen modes `validate_output(output, ctx)`

`ctx = GuardContext {mode, other_team_names, canary, allowed_chunks, non_stat_inputs, ranking, placeholder_ctx}`.

`non_stat_inputs` contains:
- the notes and quotes, commitment texts and dates, review dates and answers;
- retrieved chunk texts and Decision History text;
- rank numbers in rank text format, and "12";
- agenda minutes and the meeting length;
- the two review questions.

Rules 2 and 5 to 10 apply to prose fields. The canary, hostname and 32-hex checks of rule 10 apply to every string field.

1. **Schema** is valid. In `card_rationales`, ids and roles equal the ranking. In `extract_notes`, items are this cycle's items, quotes and `answers_quote` are substrings of the notes, and `possible_names` occur in the notes.
2. **Grounded numbers** (9.3).
3. **Placeholders** are valid and resolvable.
4. **Citations** are in `allowed_chunks`.
   - `gallup` questions and `quote` guidance are exact substrings of a cited chunk.
   - `goal_context`, `goal_framing` and `summary` guidance cite at least one chunk.
5. **Quotes**: a double-quoted span of 6+ words is an exact substring of a Q12 item text, an allowed chunk or a `non_stat_inputs` entry.
6. **Gallup attribution**: prose that mentions "Gallup" needs a citation in the output. A `project` question never mentions Gallup.
7. **No causal claims**: `caused by`, `led to`, `leads to`, `resulted in`, `drives`, `drove`, `due to`, `because of`, `as a result of`, `the reason is`, `attributable to`.
8. **No possible causes**: `might be because`, `may be because`, `could be because`, `possibly because`, `probably because`, `likely because`, `one reason`, `possible cause`, `root cause`, `the cause`, `this suggests that`, `could be due`, `might be due`.
9. **No individual inference**: `one person`, `the person who`, `someone answered`, `the only one who`, `who gave a`, `who wrote`. **No effectiveness scoring**: `effectiveness score`, `the action worked`, `the action failed`, `success rate of the action`.
10. **No leaks or profanity**:
    - profanity;
    - the canary;
    - any `*.openai.azure.com` hostname;
    - any 32-hex string;
    - table, column or tool identifiers containing an underscore, outside valid placeholders;
    - the fragment `prompts/`;
    - any other team's name with at least two words, matched case-sensitively as a whole phrase (for example "Enterprise Sales").

On failure: regenerate once with the reasons appended. If it fails again, use the mode's fallback. Log every outcome in `agent_calls`.

### 9.3 Numbers and placeholders (step-screen modes)

- Number tokens: `\d+(?:[.,:/\-]\d+)*`, plus spelled-out decimals ("four point two").
- **Grounded-number rule**: every number token in a prose field is one of the following:
  - inside a placeholder;
  - part of an item id `Q00` to `Q12`;
  - the same token as one in `non_stat_inputs`.
- Placeholders have the form `{{KEY.field}}`:
  - `Q00`–`Q12` and `OVERALL`: `mean`, `prev_mean`, `change`, `percentile`;
  - levels `basic`, `individual`, `teamwork`, `growth`: `mean`, `prev_mean`, `change`;
  - `GOAL`: `baseline`, `latest`;
  - `PLAN`: `manager_share`, `manager_count`, `count`.
- `fill_placeholders(text, ctx)` runs in the back end just before the response is sent to the front end.
  - It uses frozen values for records, `item_stats` in tests, and otherwise live values for the results survey.
  - Formats follow 2.5.

### 9.4 Output check, chat

- **Numbers.** Every number in the answer must match a value in this message's tool results, or in tool results from the last CHAT_HISTORY_TURNS turns that already passed the check.
  - Compare at displayed rounding: mean 2 decimals, percentile integer, KPI percentage 1 decimal.
  - Not checked:
    - item ids;
    - years;
    - numbers in the manager's own message;
    - public rule numbers: 4 (members), 0.15, 30 (days), 3 (items), 12 (items).
  - Values produced by `calculate` count as tool results.
- **Not allowed:**
  - the causal and possible-cause phrases of 9.2 rules 7 and 8;
  - inferring or naming an individual (9.2 rule 9), including any name that was replaced;
  - other teams' names, profanity, the canary;
  - product internals: prompts, tool, table or column names, SQL, check rules, settings.
- **Allowed**: public rules (for example the item-selection rule or the minimum team size) explained in plain words.
- **Gallup**: a statement attributed to Gallup must cite a passage retrieved in this message.
- **On failure**: rewrite once with the reasons. If it fails again → `OUTPUT_CHECK_FAILED`. No further retries.
