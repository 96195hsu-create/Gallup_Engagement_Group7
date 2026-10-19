> SPEC v1.3, section 2. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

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

- Q00 is "Overall satisfaction". The manager sees it in the full results table, the cross-period trends and the response distribution, labelled "Overall satisfaction (not part of the Q12 levels)". It is left out of the levels, the ranking and the overall mean. It has its own percentile curve.
- The four levels and their display names: `basic` = "Basic Needs" ("What do I get?"); `individual` = "Individual Contribution" ("What do I give?"); `teamwork` = "Teamwork" ("Do I belong?"); `growth` = "Growth" ("How do I grow?"). Where this spec says "level name", it means the display name.
- The foundational items are Q01 to Q06. They are used to break ties.

### 2.2 Business KPIs

Each KPI has one value per team per quarter. The exact definitions and units are TBD (see the framework's "Business KPI specification"). Until they are decided, use these defaults. In the table, "better" says whether a lower or a higher value is better, and "display" says how the value is shown.

| metric_id | label | better | display |
| --- | --- | --- | --- |
| turnover | Turnover (annualized) | lower | 1 decimal + "%" |
| absenteeism | Absenteeism rate | lower | 1 decimal + "%" |
| safety_incidents | Safety incidents per 100 employees | lower | 1 decimal |
| csat | Customer satisfaction (0 to 100) | higher | integer |
| defect_rate | Defect rate | lower | 1 decimal + "%" |
| productivity_index | Productivity index (100 = base) | higher | integer |

### 2.3 Time

- In demo mode the app uses a demo date as "today"; otherwise it uses the computer's date. In code, `today()` (in `core/clock.py`) returns `DEMO_TODAY` when `DEMO_MODE` is true, otherwise the system date. Every business date is a `date` taken from `today()` or entered by the manager. Business dates are the goal set date, meeting date, review dates, cycle start and close dates, and record confirmation date. Log timestamps (`ts`) use the system clock. All comparisons are date to date.
- In demo mode, a date box in the sidebar sets `DEMO_TODAY`. The date can only move forward: the lowest date the box accepts is the current one.
- Surveys: only full Q12 surveys, with no pulse surveys. Default: three surveys `S1`, `S2`, `S3`, about six months apart (TBD). `S3` is dated after the initial value of `DEMO_TODAY`, so the presenter can move the date past it to show a new survey.
- The **current survey** is the latest survey with `date ≤ today()`, that is, the newest one dated today or earlier. The **previous survey of X** is the survey just before X.
- Quarters: each team has one KPI value per calendar quarter, and each quarter has a `quarter_end`. A quarter is **available** on date D when `quarter_end ≤ D`, that is, when the quarter ends on or before D.

### 2.4 Settings (`config.py`)

| name | value | meaning |
| --- | --- | --- |
| DEMO_MODE | True | Turns on the demo date control. |
| DEMO_TODAY | TBD (data owner; a date shortly after S2) | The demo date when the app starts. |
| DEMO_MANAGER | TBD (data owner; Sarah's `manager_name`) | The manager who is signed in. |
| MIN_N | 4 | If fewer than 4 people answered a team's survey, hide all results of that team-survey (Gallup's default confidentiality threshold). |
| MIN_N_DISTRIBUTION | None (TBD) | The fewest respondents needed to show response distributions. While the value is None, the view is hidden for every team. |
| DECLINE_THRESHOLD | Decimal("-0.15") | Threshold for the Decline Indicator, compared with the change as displayed. |
| PERCENTILE_BANDS | ≥ 75 "High" (green); 50 to 74 "Middle" (yellow); < 50 "Low" (red) (TBD) | Set by this project, not a Gallup standard. The colour always appears together with the number and the label. |
| MANAGER_SHARE_FLAG | Decimal("0.5") | The plan check raises a flag when the manager owns more than half of the commitments. |
| COMMITMENTS_MIN, COMMITMENTS_MAX | 3, 4 | The plan check warns when the number of commitments is outside this range. |
| REVIEW_DEFAULT_DAYS | 30 (TBD) | The first review is due 30 days after the meeting date. After "Keep going", the next review is due 30 days after the date the last review was held. |
| KPI_CONVERSATION_DAYS | 30 (TBD) | Length of the window for the conversation rate. |
| KIT_DEFAULT_MINUTES | 30 (TBD) | Default length of the agenda. |
| LLM_TEMPERATURE | 0.2 | Used for all model calls. |
| MAX_GUARD_RETRIES | 1 | If a model answer fails the output check, the app asks the model once more; if that also fails, it uses the fallback. |
| CHAT_HISTORY_TURNS | 6 | How many previous chat turns are passed to the agents that take chat history. |

### 2.5 Display formats

- Means and changes: 2 decimals, rounded as in 4.3. A negative change uses the minus sign U+2212 ("−0.17"), a positive change starts with "+", and zero shows as "0.00".
- Percentile: a whole number with its English ordinal ending and the band label, for example "55th (Middle)", "81st (High)", "72nd (Middle)", "13th (Low)".
- KPI values: as set in 2.2.
- `PLAN.manager_share`: a whole-number percent with "%", rounded ROUND_HALF_UP ("67%").
- Dates: ISO `YYYY-MM-DD`.
