-- SYNTHETIC DATA - for demo purposes only.
-- Cleaned layer v1.0, step 3: star schema (4 dims, 4 facts). Built from the cleaned tables in the same database.
-- Join rules: survey_period always together with organization_id; LEFT JOIN for team-period facts; departments
-- from dim_team; age/tenure only in fact_survey_response; check row counts after every join (pipeline/checks.py).
-- Survey data and employees are never joined: there is no key, and none may be built.

CREATE TABLE dim_team (
  team_id TEXT PRIMARY KEY, team_name TEXT NOT NULL, department_id TEXT NOT NULL, department_name TEXT NOT NULL,
  department_type TEXT NOT NULL, region TEXT NOT NULL, organization_id TEXT NOT NULL, organization_name TEXT NOT NULL,
  is_current INTEGER NOT NULL);  -- 1 = the team still exists on the extract date (all 38 in v3.4)
INSERT INTO dim_team
SELECT t.team_id, t.team_name, d.department_id, d.department_name, d.department_type, t.region,
       o.organization_id, o.organization_name, 1
FROM teams t JOIN departments d USING (department_id) JOIN organizations o USING (organization_id);

CREATE TABLE dim_survey_period (
  organization_id TEXT NOT NULL, survey_period TEXT NOT NULL, survey_year INTEGER NOT NULL,
  fielding_start TEXT NOT NULL, fielding_end TEXT NOT NULL, results_released TEXT NOT NULL,
  PRIMARY KEY (organization_id, survey_period));
INSERT INTO dim_survey_period
SELECT organization_id, survey_period, CAST(substr(survey_period, 1, 4) AS INTEGER), fielding_start, fielding_end, results_released
FROM survey_periods;

CREATE TABLE dim_q12_item (
  item_id TEXT PRIMARY KEY, item_label TEXT NOT NULL, hierarchy_level TEXT NOT NULL, hierarchy_order INTEGER NOT NULL);
INSERT INTO dim_q12_item
SELECT item_id, item_label, hierarchy_level,
       CASE hierarchy_level WHEN 'Basic Needs' THEN 1 WHEN 'Individual' THEN 2 WHEN 'Teamwork' THEN 3 ELSE 4 END
FROM q12_items WHERE item_id GLOB 'Q[01][0-9]';   -- the 12 items; overall_satisfaction lives in fact_survey_response

CREATE TABLE dim_action (
  action_id TEXT PRIMARY KEY, team_id TEXT NOT NULL REFERENCES dim_team(team_id),
  item_id TEXT NOT NULL REFERENCES dim_q12_item(item_id), action_type TEXT NOT NULL, action_title TEXT NOT NULL,
  owner TEXT NOT NULL, status TEXT NOT NULL, created_date TEXT NOT NULL, due_date TEXT NOT NULL, expected_outcome TEXT);
INSERT INTO dim_action
SELECT action_id, team_id, issue_focus, action_type, action_title, owner, status, substr(created_at, 1, 10), due_date,
       expected_outcome
FROM management_actions;

CREATE TABLE fact_survey_response (
  response_id TEXT PRIMARY KEY, team_id TEXT NOT NULL REFERENCES dim_team(team_id), organization_id TEXT NOT NULL,
  survey_period TEXT NOT NULL, response_status TEXT NOT NULL, overall_satisfaction REAL,
  department_at_survey TEXT NOT NULL, age_band TEXT NOT NULL, tenure_band TEXT NOT NULL,  -- team-level use only
  FOREIGN KEY (organization_id, survey_period) REFERENCES dim_survey_period(organization_id, survey_period));
INSERT INTO fact_survey_response
SELECT r.response_id, r.team_id, t.organization_id, r.survey_period, r.response_status, r.overall_satisfaction,
       r.department, r.age_band, r.tenure_band
FROM survey_responses r JOIN dim_team t USING (team_id);

CREATE TABLE fact_survey_answer (
  response_id TEXT NOT NULL REFERENCES fact_survey_response(response_id), item_id TEXT NOT NULL REFERENCES dim_q12_item(item_id),
  team_id TEXT NOT NULL, organization_id TEXT NOT NULL, survey_period TEXT NOT NULL,
  score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
  PRIMARY KEY (response_id, item_id));
INSERT INTO fact_survey_answer
SELECT r.response_id, i.item_id, r.team_id, t.organization_id, r.survey_period,
       CASE i.item_id WHEN 'Q01' THEN r.Q01 WHEN 'Q02' THEN r.Q02 WHEN 'Q03' THEN r.Q03 WHEN 'Q04' THEN r.Q04
                      WHEN 'Q05' THEN r.Q05 WHEN 'Q06' THEN r.Q06 WHEN 'Q07' THEN r.Q07 WHEN 'Q08' THEN r.Q08
                      WHEN 'Q09' THEN r.Q09 WHEN 'Q10' THEN r.Q10 WHEN 'Q11' THEN r.Q11 ELSE r.Q12 END AS score
FROM survey_responses r CROSS JOIN dim_q12_item i JOIN dim_team t ON t.team_id = r.team_id
WHERE score IS NOT NULL;   -- unanswered items get no row

CREATE TABLE fact_team_period (
  team_id TEXT NOT NULL REFERENCES dim_team(team_id), organization_id TEXT NOT NULL, survey_period TEXT NOT NULL,
  eligible_count INTEGER NOT NULL, response_count INTEGER NOT NULL, response_rate REAL,
  measured_from TEXT, measured_to TEXT, customer_experience_score REAL, turnover_rate REAL, absenteeism_rate REAL,
  quality_score REAL, departures INTEGER, is_reportable INTEGER NOT NULL,   -- n = response_count; reportable = n >= 5
  productivity_rate REAL, safety_incident_rate REAL, gross_margin_rate REAL, shrinkage_rate REAL,  -- v3.5 KPIs
  PRIMARY KEY (team_id, survey_period));
INSERT INTO fact_team_period
SELECT p.team_id, t.organization_id, p.survey_period, p.eligible_count, p.response_count,
       ROUND(1.0 * p.response_count / NULLIF(p.eligible_count, 0), 3),
       b.measured_from, b.measured_to, b.customer_experience_score, b.turnover_rate, b.absenteeism_rate, b.quality_score,
       (SELECT COUNT(*) FROM employees e WHERE e.team_id = p.team_id
          AND e.termination_date BETWEEN b.measured_from AND b.measured_to),
       p.response_count >= 5,
       b.productivity_rate, b.safety_incident_rate, b.gross_margin_rate, b.shrinkage_rate
FROM survey_participation p JOIN dim_team t USING (team_id)
LEFT JOIN business_outcomes b ON b.team_id = p.team_id AND b.survey_period = p.survey_period;

-- score_delta: baseline = latest survey released on or before the action was created; comparison = latest survey
-- released on or before the follow-up, if newer than the baseline; both n >= 5, otherwise NULL.
CREATE TABLE fact_action_followup (
  followup_id TEXT PRIMARY KEY, action_id TEXT NOT NULL REFERENCES dim_action(action_id), followup_date TEXT NOT NULL,
  outcome_status TEXT NOT NULL, qualitative_feedback TEXT, baseline_period TEXT, comparison_period TEXT, score_delta REAL);
INSERT INTO fact_action_followup
WITH f AS (
  SELECT f.*, a.team_id, a.item_id, a.created_date, t.organization_id
  FROM action_followups f JOIN dim_action a USING (action_id) JOIN dim_team t ON t.team_id = a.team_id
), b AS (
  SELECT f.*,
    (SELECT sp.survey_period FROM dim_survey_period sp WHERE sp.organization_id = f.organization_id
       AND sp.results_released <= f.created_date ORDER BY sp.results_released DESC LIMIT 1) AS baseline_period,
    (SELECT sp.survey_period FROM dim_survey_period sp WHERE sp.organization_id = f.organization_id
       AND sp.results_released <= f.followup_date ORDER BY sp.results_released DESC LIMIT 1) AS latest_period
  FROM f
), m AS (
  SELECT team_id, survey_period, item_id, AVG(score) AS item_mean FROM fact_survey_answer GROUP BY 1, 2, 3
)
SELECT b.followup_id, b.action_id, b.followup_date, b.outcome_status, b.qualitative_feedback, b.baseline_period,
       CASE WHEN b.latest_period <> b.baseline_period THEN b.latest_period END,
       CASE WHEN b.latest_period <> b.baseline_period AND p0.response_count >= 5 AND p1.response_count >= 5
            THEN ROUND(m1.item_mean - m0.item_mean, 2) END
FROM b
LEFT JOIN m m0 ON m0.team_id = b.team_id AND m0.survey_period = b.baseline_period AND m0.item_id = b.item_id
LEFT JOIN m m1 ON m1.team_id = b.team_id AND m1.survey_period = b.latest_period AND m1.item_id = b.item_id
LEFT JOIN survey_participation p0 ON p0.team_id = b.team_id AND p0.survey_period = b.baseline_period
LEFT JOIN survey_participation p1 ON p1.team_id = b.team_id AND p1.survey_period = b.latest_period;
