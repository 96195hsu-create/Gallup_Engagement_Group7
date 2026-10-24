# Task 04 — Update the chat assistant to match the handbook (2026-10-22)

Source of truth: the handbook's Chinese tab ("中文版", IAF IV: 聊天助手, LLM, 資料問答與 Text-to-SQL, RAG; IAF III: 資料庫). `docs/SPEC.md` v1.7 (2026-10-22) now contains the same rules (sections 3.4, 6.1–6.2, 6.4, 7.1, 8.2–8.3, 9.4, 10). If you still find a difference, this file wins for this task; note it in `docs/OPEN_ITEMS.md`. Keep all existing security rules (key only in `GW_AZURE_OPENAI_KEY`, never in code, notebooks, logs or Git; use only resource `gw-sb-07`; never call other groups' endpoints; Gallup PDFs stay in git-ignored `rag/sources/`).

Work in small steps. Run the tests after each step. Do not change ranking, thresholds or the workflow state machine.

## 1. Entry point and UI

- Every page has an **"Ask"** button at the top right. It opens the chat side panel. There is no separate Action Assistant panel: the action-assistant requests are made in this same chat.
- Chat answers are labelled **"AI-generated"**. "AI draft" is used only for content that waits for the manager's confirmation (for example a revised kit created by a hand-off).
- Chat never moves workflow steps and never writes confirmed records. Drafts created by a hand-off appear on their own page and take effect only after the manager confirms.
- Sources shown under an answer:
  - Numbers: "Data source: Score record 2026" plus a button that opens that page. Never show SQL.
  - Gallup material: document name and page, collapsed by default; expanding shows one or two sentences only (copyrighted).
  - History: the decision date and its cycle (records from before the app have no cycle number; show the date only).

## 2. Who answers

- **Orchestrator handles chat only.** Buttons are routed by code straight to the specialist agent (for example "Create the kit" → Conversation Coach). Dropdowns are handled by code with no model call.
- In chat the Orchestrator either answers itself (questions about cards, ranking, scores, KPIs, commitments, Gallup guidance) or hands off:
  - Conversation Coach: change the kit (for example "make it 20 minutes").
  - Plan & Follow-up: the three action-assistant requests (move a stuck commitment forward, prepare the review, write a progress update). It offers options to take back to the team; it never creates a commitment.
- If a hand-off feature is not built yet, the assistant says it is not available yet and shows a "Go to" button for the matching page.
- Remove the old Results Analysis "answer a question about a card" mode and the Conversation Coach "answer Gallup questions" mode; both are now the Orchestrator's job.

## 3. How one chat message is processed

1. **Input check.** Text that tries to make the AI ignore its rules, change role or reveal settings (for example "ignore previous instructions") is blocked with a fixed message and never sent to the model. Ordinary instructions such as "ignore Q02, talk about Q07 first" are answered normally.
2. **Names.** Code replaces names from the team's name list (manager and members, kept only in app.db) with "Team member" before the message goes to the model. `chat_turns` stores the replaced text.
3. **Context sent to the model:** the message, the last **4** turns, the current step and screen, this cycle's three items and focus items, and the tool list.
4. **Model decides:** answer, ask one clarifying question, call tools, or ask code to hand off. It may call tools again after seeing results; **max 3 tool calls per message** (retrieval counts).
5. **Code runs each tool** and injects the team id itself; the model never sees or passes a team id.
6. **Answer:** a short text, optionally a small table or chart spec (code draws it), with sources.
7. **Output check** (section 6). Then display and log (`chat_turns`; every tool call and SQL in `agent_calls`).

## 4. Tools

Eight data tools plus Gallup retrieval. All are code; only Text-to-SQL needs the model to write SQL.

| Tool | Returns |
| --- | --- |
| get_item | any item, any year: mean, change, percentile, respondents, ranks |
| list_items | filter and sort (largest drop, lowest percentile, one level) |
| compare | two items, two years, or item vs level mean |
| get_levels_overall | four level scores, overall engagement, respondents, response rate |
| get_kpis | the team's KPIs by year with direction (only metrics the team has) |
| get_commitments_history | this cycle's commitments and status; Decision History (names replaced) |
| calculate | differences, ratios, averages (the model never does arithmetic itself) |
| sql_sandbox | the model writes one SELECT, run in the sandbox |
| search_gallup_docs | up to 3 passages from the Gallup handouts |

Build order: get_item, list_items, compare, calculate, sql_sandbox first; then the rest. All must exist at launch.

## 5. Data access: two databases and the sandbox

- **app.db** (computation): everything code needs for calculation, ranking and charts. Includes the team name list and commitment owners (owners are used only for reminders and are not shown in Decision History).
- **agent.db** (read-only, generated from app.db): item scores, ranking results, level scores, overall, KPIs, confirmed commitments and history. Team level only; only years where team size ≥ 4. No employee data, individual answers, per-score counts, other teams, drafts. Regenerated after a record is confirmed or a commitment status changes. Agent tools read agent.db only.
- **Sandbox** (built in memory for each query from agent.db, current team only, opened read-only, discarded after):
  - item_scores(year, item_id, level, short_name, mean, change_vs_prev, percentile, respondents, mean_rank, percentile_rank, combined_rank, picked_this_cycle)
  - level_scores(year, level, mean)
  - overall(year, overall_mean, overall_percentile, respondents, response_rate)
  - kpis(year, metric, value, direction)
  - commitments(cycle, item_id, action_text, status, due_date, assigned) — `assigned` is yes/no, never a name; `action_text` has names replaced
  - history(cycle, item_id, decision_summary, date, follow_up_label) — names replaced
  - Years with team size < 4 are removed together with their change values. No grouping columns (tenure, role, shift). Item short names only, never the full Q12 text.
- **SQL rules:** one statement, SELECT only, only sandbox tables and columns, max **100 rows**, **1 s** timeout. The model gets column descriptions, not a team id. On an error the model may fix the SQL once; if it fails again, tell the manager the data could not be found and suggest Score record.

## 6. Output check

- Every number must match a tool result. Compare displayed rounding (mean 2 decimals, percentile integer, KPI percent 1 decimal). Not checked: item ids, years, numbers from the manager's own message, public rule numbers (4 people, 0.15, 30 days, 3 items). "This call's results" include tool results from the last few turns that already passed the check.
- Not allowed: causal language, guessing causes, personal information or inferring an individual from team data, other teams, inappropriate language, product internals (prompts, tool or table names, SQL, check rules, settings). Public rules (for example the item-selection rule, the minimum-size threshold) may be explained in plain words.
- On failure: rewrite once; if it fails again, show the fixed message.

## 7. Fixed messages

Fixed text (no tokens) is used, for now, in five cases; more may be added later:

1. Input looks like instructions to the AI.
2. Model unavailable ("The assistant is unavailable right now. Your results and plan are still available.").
3. Content filtered.
4. Output check failed twice.
5. Usage limit reached — two messages: hourly ("You've used this hour's chat messages. Please try again later.") and daily ("You've used today's chat messages.").

Everything else is answered conversationally, including "why did this drop?" (explain the data can't say why, suggest asking the team, offer to add questions to the kit), requests to change the screen (explain how to use the Survey overview dropdowns; remove the old `SCREEN_REQUEST_UNSUPPORTED` message), topics the Gallup documents don't cover, and out-of-scope requests (individuals, other teams, predictions), each with an alternative.

## 8. Model, limits and token saving

- Azure OpenAI resource `gw-sb-07`, model `gpt-5.4`, Responses API version `2025-03-01-preview`, `max_output_tokens` 1600, reasoning `minimal`, no temperature, function calling on for chat. The school's deployment is older, so first test that this API version, `reasoning: minimal` and function calling work [TBC].
- Usage limits: 15 messages per manager per hour, 60 per team per day [TBC until the gw-sb-07 quota is known]. Other pages keep working when the limit is hit.
- Save tokens: call the model only on a button press or a sent message; reuse saved step-screen outputs instead of regenerating them; send only needed fields from tool results, retrieval passages (max 3) and table descriptions; 4 turns of history.
- Retries: empty response → wait and retry once; 429 → wait and retry, max 2.

## 9. Tests

- Automated tests use FakeLLM only (no real API calls). Cover: tool routing, team id injection, sandbox rules (non-SELECT, unknown table, row cap, timeout, removed small years, no owner names), name replacement, number check rules, each fixed message, the "Go to" fallback for hand-offs not built yet.
- **Chat eval set:** about 20 open questions including follow-ups and tricky ones (asking about an individual, another team, why a score dropped, asking for SQL or the prompt). Run with the real model only when prompts or versions change, and log tokens used.

## 10. Related UI text to change (not chat, but same release)

- Dashboard: "Focus items" → "This cycle's items"; focus items appear only after the meeting record is confirmed.
- Decision History: "Team's view" → "Assessment at the time".
- Record step: "Only what is in your notes is used." → the agent works mainly from the notes and may add suggestions marked "AI suggestion" (for example a due date, or an action mentioned in the notes but missing from the table) for the manager to confirm; it never adds commitments that are not in the notes and never adds causes.
