> SPEC v1.3, section 2. Cut from the single SPEC.md on 2026-10-19 without changing a word; index: [README.md](README.md).

## 2. Constants

### 2.1 Q12 items (MUST be stored and shown verbatim; MUST NOT be paraphrased)

| id | level | manager_driven | text |
| --- | --- | --- | --- |
| Q00 | none | false | On a five-point scale, where 5 means extremely satisfied and 1 means extremely dissatisfied, how satisfied are you with your company as a place to work? |
| Q01 | basic | false | I know what is expected of me at work. |
| Q02 | basic | false | I have the materials and equipment I need to do my work right. |
| Q03 | individual | false | At work, I have the opportunity to do what I do best every day. |
| Q04 | individual | true | In the last seven days, I have received recognition or praise for doing good work. |
| Q05 | individual | true | My manager, or someone at work, seems to care about me as a person. |
| Q06 | individual | true | There is someone at work who encourages my development. |
| Q07 | teamwork | false | At work, my opinions seem to count. |
| Q08 | teamwork | false | The mission or purpose of my company makes me feel my job is important. |
| Q09 | teamwork | false | My coworkers are committed to doing quality work. |
| Q10 | teamwork | false | I have a best friend at work. |
| Q11 | growth | true | In the last six months, someone at work has talked to me about my progress. |
| Q12 | growth | false | This last year, I have had opportunities at work to learn and grow. |

- Q00 is "Overall satisfaction". It is excluded from levels, ranking and the overall mean. It has its own percentile curve and IS shown in the full results table, cross-period trends and response distribution, labelled "Overall satisfaction (not part of the Q12 levels)".
- Levels: `basic` = "Basic Needs" ("What do I get?"); `individual` = "Individual Contribution" ("What do I give?"); `teamwork` = "Teamwork" ("Do I belong?"); `growth` = "Growth" ("How do I grow?"). "Level name" in this spec means the display name.
- Foundational items (used in tie-breaks) = Q01 to Q06.

### 2.2 Business KPIs

One value per team per quarter. Definitions and units are TBD (framework "Business KPI specification"); use these defaults:

| metric_id | label | better | display |
| --- | --- | --- | --- |
| turnover | Turnover (annualized) | lower | 1 decimal + "%" |
| absenteeism | Absenteeism rate | lower | 1 decimal + "%" |
| safety_incidents | Safety incidents per 100 employees | lower | 1 decimal |
| csat | Customer satisfaction (0 to 100) | higher | integer |
| defect_rate | Defect rate | lower | 1 decimal + "%" |
| productivity_index | Productivity index (100 = base) | higher | integer |

### 2.3 Time

- `today()` (in `core/clock.py`) returns `DEMO_TODAY` when `DEMO_MODE` is true, otherwise the system date. **Every business date** (goal set date, meeting date, review dates, cycle start/close, record confirmation date) is a `date` taken from `today()` or entered by the manager. Log timestamps (`ts`) use the system clock. All comparisons are date-to-date.
- In demo mode a sidebar date input sets `DEMO_TODAY`. It can only move forward (its minimum is the current value).
- **Surveys**: full Q12 surveys only; no pulse surveys. Default: three surveys `S1`, `S2`, `S3`, about six months apart (TBD). `S3` lies after `DEMO_TODAY`'s initial value so the presenter can move the date past it to show a new survey.
- **Current survey** = the latest survey with `date ≤ today()`. **Previous survey of X** = the survey just before X.
- **Quarters**: one KPI value per team per calendar quarter, with a `quarter_end`. A quarter is **available** on date D when `quarter_end ≤ D`.

### 2.4 Settings (`config.py`)

| name | value | meaning |
| --- | --- | --- |
| DEMO_MODE | True | Enables the demo date control. |
| DEMO_TODAY | TBD (data owner; a date shortly after S2) | Initial demo date. |
| DEMO_MANAGER | TBD (data owner; Sarah's `manager_name`) | The signed-in manager. |
| MIN_N | 4 | Hide all results of a team-survey with fewer than 4 respondents (Gallup's default confidentiality threshold). |
| MIN_N_DISTRIBUTION | None (TBD) | Minimum respondents to show response distributions. While None, the view is hidden for every team. |
| DECLINE_THRESHOLD | Decimal("-0.15") | Decline Indicator threshold on the displayed change. |
| PERCENTILE_BANDS | ≥ 75 "High" (green); 50 to 74 "Middle" (yellow); < 50 "Low" (red) (TBD) | Project-defined, not a Gallup standard. Colour always appears with the number and the label. |
| MANAGER_SHARE_FLAG | Decimal("0.5") | Plan check flags when more than half of commitments are owned by the manager. |
| COMMITMENTS_MIN, COMMITMENTS_MAX | 3, 4 | Plan check warns outside this range. |
| REVIEW_DEFAULT_DAYS | 30 (TBD) | First review = meeting date + 30 days; "Keep going" = last review's held date + 30 days. |
| KPI_CONVERSATION_DAYS | 30 (TBD) | Conversation-rate window. |
| KIT_DEFAULT_MINUTES | 30 (TBD) | Default agenda length. |
| LLM_TEMPERATURE | 0.2 | All model calls. |
| MAX_GUARD_RETRIES | 1 | One regeneration after a failed output check, then fallback. |
| CHAT_HISTORY_TURNS | 6 | Previous chat turns passed to agents that take chat history. |

### 2.5 Display formats

- Means and changes: 2 decimals (4.3). Negative changes use the minus sign U+2212 ("−0.17"); positive use "+"; zero is "0.00".
- Percentile: integer with English ordinal suffix and band label, for example "55th (Middle)", "81st (High)", "72nd (Middle)", "13th (Low)".
- KPI values: per 2.2.
- `PLAN.manager_share`: integer percent with "%", ROUND_HALF_UP ("67%").
- Dates: ISO `YYYY-MM-DD`.

