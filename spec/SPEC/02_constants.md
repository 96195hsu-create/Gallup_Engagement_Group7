> SPEC v1.7 (2026-10-22), section 2 Constants (2.1–2.5). Verbatim team text; do not reword.

## 2. Constants

### 2.1 Q12 items

Item text MUST be loaded from the dataset item file (`q12_items.csv`), stored once in the back-end config, and locked by a test that compares all 13 texts with the file. Q12 text is Gallup's proprietary content, course use only.

The file wins over this reference: Q05 uses "My supervisor, or someone at work…", Q09 uses "My associates or fellow employees…", and Q00 asks about the "organization" as a place to work.

| id | level | manager_driven |
| --- | --- | --- |
| Q00 | none | false |
| Q01, Q02 | basic | false |
| Q03 | individual | false |
| Q04, Q05, Q06 | individual | true |
| Q07, Q08, Q09, Q10 | teamwork | false |
| Q11 | growth | true |
| Q12 | growth | false |

- Q00 is "Overall satisfaction (not part of the Q12 levels)". It is excluded from levels, ranking and the overall mean, and has its own Synthetic Benchmark.
- Levels:
  - `basic` = "Basic Needs" ("What do I get?")
  - `individual` = "Individual Contribution" ("What do I give?")
  - `teamwork` = "Teamwork" ("Do I belong?")
  - `growth` = "Growth" ("How do I grow?")
- Foundational items (used in tie-breaks) = Q01 to Q06.
- Each item also has a **short name** (for example Q07 "Opinions count"). Short names are used in chat and in `agent.db`; the full text is never sent in chat answers. The short names are project-written and listed in the data dictionary (TBD: the team approves the list).

### 2.2 Business KPIs

There are eight metrics. Each has one value per team per year, covering the 12 months up to that year's survey. They are taken from the 11 outcome categories of Gallup's Q12 meta-analysis (11th edition, 2024).

The first four are already in the dataset. The last four MUST be added to the dataset by the data owner, and the dataset README updated, before the app uses them. Until then they have no values.

Where a metric does not apply to a team, the value is **blank (NULL), never 0**. All definitions are **[TBC]**.

| metric_id | label | better | stored | display | definition | applies to |
| --- | --- | --- | --- | --- | --- | --- |
| turnover_rate | Turnover rate | lower | fraction | ×100, 1 decimal + "%" | departures ÷ average monthly headcount, all exits | all teams |
| absenteeism_rate | Absenteeism rate | lower | fraction | ×100, 1 decimal + "%" | unplanned absence hours ÷ scheduled hours | all teams |
| customer_experience_score | Customer experience score | higher | 0 to 100 | 1 decimal | customer satisfaction over the 12 months; Gallup category "customer loyalty/engagement" | teams with external customers |
| quality_score | Quality score | higher | 0 to 100 | 1 decimal | operational quality composite; Gallup category "quality (defects)" | all teams |
| productivity_rate | Productivity | higher | fraction | ×100, 1 decimal + "%" | actual output ÷ the team's target output, in the department's own unit (for example cases handled) | all teams (new) |
| safety_incident_rate | Safety incidents | lower | number | 2 decimals | recordable incidents per 200,000 hours worked | field teams such as Fulfillment, Field Services, Facilities (new) |
| profitability_margin | Profitability | higher | fraction | ×100, 1 decimal + "%" | gross margin of the team's business (gross profit ÷ revenue) | sales teams (new) |
| shrinkage_rate | Shrinkage | lower | fraction | ×100, 1 decimal + "%" | inventory loss value ÷ inventory or shipment value | inventory teams such as Fulfillment, Logistics Planning (new) |

- **Goal selector**: lists all eight metrics. A metric with no value for this team on the baseline year is shown grey and cannot be selected, with `KPI_NOT_AVAILABLE` beside it.
- **Business results** (Survey overview, Score record, chat): only the metrics the team has values for.
- Change since the previous year, by the metric's `better` direction:
  - percentages: "4.9 pts better";
  - scores: "2.4 worse";
  - rates: "0.30 better";
  - "same" when the displayed change is 0.
- The KPI values are generated data. Their relation to engagement was set by the generator, so the app never presents it as evidence.

### 2.3 Time

- `today()` (in `core/clock.py`) returns the computer's date. `DEMO_TODAY` in `.env` fixes the date for a rehearsal (team decision 2026-11-01, OPEN_ITEMS #64).
- **Every business date** is a `date` from `today()` or entered by the manager. This covers the goal set date, meeting date, due dates, reminder dates, review dates, cycle start and close, and confirmation date.
- Log timestamps use the system clock. Comparisons are date-to-date.
- The sidebar's Demo date picker moves the date ahead, never back. A date picked ahead holds until the real date reaches it or the backend restarts.
- **Surveys**: annual full Q12 surveys from the dataset (2024, 2025, 2026); no pulse surveys. A survey's date is its results release date (2026: 2026-09-30).
- **Current survey** = the latest survey with `date ≤ today()`. **Previous survey of X** = the survey just before X.
- **Business years**: a year is **available** on date D when its `available_on` (that year's survey date) ≤ D.

### 2.4 Settings (back-end config)

| name | value | meaning |
| --- | --- | --- |
| DEMO_MODE | True | Enables the Demo date picker. |
| DEMO_TODAY | unset | Unset: the computer's date. Set in `.env` (for example 2026-10-14) to fix the date; the tests do. |
| DEMO_TEAM | "Support Center - Evening" | Team selected at start-up. |
| DEMO_MANAGER | "Demo Manager" | The signed-in manager (the dataset has manager ids only). In demo mode the team switcher lists all teams. |
| MIN_N | 4 | Hide all results of a team-survey when the **number of respondents** to that survey (`team_survey.n_respondents`) is below 4 (decided 2026-11-16, OPEN_ITEMS #88: with 3 answers one person's answers can be worked out). This is a project decision; the Gallup source is [TBC]. The dataset's own rule is 5; the team keeps 4. One constant, read by the front end through the API, never a literal. |
| FORM_MIN_N | 4 | Demo 1. Show nothing from the pre-meeting form below this many **responses**. |
| MAX_ACTIVE_CYCLES | 1 | Demo 0 value. Demo 1 sets it to 3. |
| MAX_FOCUS_ITEMS | 3 | Focus items per cycle (recommended: 1). |
| ALLOW_SKIP_MEET_STEPS | True | Steps 3 and 4 may be skipped (2 → 5). Always true in Demo 0. |
| REMINDER_DAYS_BEFORE | (7, 1) | Owner reminders before the due date, plus one the day after it while not done. |
| MONDAY_SUMMARY | True | Weekly summary to the manager while the cycle has open commitments. |
| MIN_N_DISTRIBUTION | None (TBD) | While None, the response distribution view is hidden for every team. |
| DECLINE_THRESHOLD | Decimal("-0.15") | Compared with the displayed change. |
| PERCENTILE_BANDS | ≥ 75 "High"; 50 to 74 "Middle"; < 50 "Low" | Project-defined. Shown as colour + number + label. |
| MANAGER_SHARE_FLAG | Decimal("0.5") | Plan check flags when more than half of commitments are owned by the manager. |
| COMMITMENTS_MIN, COMMITMENTS_MAX | 3, 4 | Plan check warns outside this range. |
| REVIEW_DEFAULT_DAYS | 30 (TBD) | First review default = meeting date + 30 days. Keep going = last review's held date + 30 days. |
| KPI_CONVERSATION_DAYS | 30 (TBD) | Conversation-rate window. |
| KIT_MINUTES_OPTIONS | (20, 30, 45, 60); default 30 | Meeting length choices in step 2. |
| NOTES_UPLOAD_MAX_BYTES | 2 MB | Meeting-notes upload limit. |
| LLM_DEPLOYMENT | "gpt-5.4" | Every mode. Use `gpt-5.4-mini` only if the team later decides it for simple work because of usage limits or speed. |
| LLM_API_VERSION | "2025-03-01-preview" [TBC: test on gw-sb-07] | Responses API. |
| LLM_MAX_OUTPUT_TOKENS | 1600 | Never lower. |
| LLM_REASONING_EFFORT | "minimal" [TBC: test on gw-sb-07] | |
| MAX_GUARD_RETRIES | 1 | One rewrite after a failed output check, then fallback or `OUTPUT_CHECK_FAILED`. |
| CHAT_HISTORY_TURNS | 4 | Previous chat turns sent with a chat message. |
| CHAT_MAX_TOOL_CALLS | 3 | Tool calls per chat message; retrieval counts. |
| SQL_MAX_ROWS, SQL_TIMEOUT_S | 100, 1 | Sandbox limits (8.3). |
| RAG_K_CARD, RAG_K_KIT_ITEM, RAG_K_KIT_AGENDA, RAG_K_CHAT | 3, 3, 2, 3 | Passages retrieved (section 11). |
| CHAT_LIMIT_PER_MANAGER_HOUR | 15 [TBC] | Chat messages per manager per hour. |
| CHAT_LIMIT_PER_TEAM_DAY | 60 [TBC] | Chat messages per team per day. |
| AZURE_ENDPOINT | "https://gw-sb-07.openai.azure.com/" | Not secret. |
| CANARY | random string generated at each back-end start-up | Not secret, never logged or stored; substituted into `prompts/shared_rules.md`. |

### 2.5 Display formats and labels

- Means and changes: 2 decimals. Negative changes use U+2212 ("−0.17"); positive changes use "+"; zero is "0.00".
- Percentile: integer, English ordinal suffix, band label, for example "83rd (High)", "37th (Low)", "71st (Middle)", "13th (Low)".
- KPI values per 2.2. `PLAN.manager_share`: integer percent ("67%"). Dates: ISO `YYYY-MM-DD`.
- Every screen shows "Synthetic demo data".
- Model-written content that waits for the manager's confirmation is labelled **"AI draft"**. Chat answers are labelled **"AI-generated"**. Unconfirmed additions inside a draft are labelled **"AI suggestion"**.
- `EVIDENCE_NOTE` is shown next to KPI numbers and next to before/after values.
- Spelling in the UI: "Favorite" (not "Favourite").
