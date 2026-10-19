-- SYNTHETIC DATA - for demo purposes only.
-- Cleaned layer v1.0, step 5: the agent-only database (attached as `agent`). Team level only, is_reportable = 1.
-- Never copied: employees, manager_assignments, teams.manager_id, survey_responses, fact_survey_response,
-- fact_survey_answer, means with is_reportable = 0, _dataset_metadata.

CREATE TABLE agent._about (key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO agent._about VALUES
  ('data_type', 'SYNTHETIC - demo only'),
  ('source', 'data/cleaned/engagement_clean.sqlite, cleaned layer v1.0'),
  ('privacy', 'team level only; results only for team-years with at least 5 respondents');

CREATE TABLE agent.team_item_means AS
SELECT team_id, organization_id, survey_period, item_id, item_mean, n_respondents
FROM agg_team_item_means WHERE is_reportable = 1;

CREATE TABLE agent.team_hierarchy_means AS
SELECT team_id, organization_id, survey_period, hierarchy_level, level_mean, n_respondents
FROM agg_team_hierarchy_means WHERE is_reportable = 1;

CREATE TABLE agent.team_engagement_outcomes AS
SELECT * FROM agg_team_engagement_outcomes WHERE is_reportable = 1;

CREATE TABLE agent.team_composition AS SELECT * FROM agg_team_composition;

CREATE TABLE agent.team_directory AS
SELECT t.organization_id, t.team_id, t.team_name, t.department_id, t.department_name, t.department_type, t.region,
       (SELECT COUNT(*) FROM employees e WHERE e.team_id = t.team_id AND e.active_status <> 'departed') AS current_headcount
FROM dim_team t;

CREATE TABLE agent.team_periods AS
SELECT team_id, organization_id, survey_period, eligible_count AS invited_count, response_count, response_rate,
       measured_from, measured_to, customer_experience_score, turnover_rate, absenteeism_rate, quality_score, departures
FROM fact_team_period;

CREATE TABLE agent.action_followups AS
SELECT f.*, a.team_id, a.item_id, a.action_type, a.action_title, a.owner, a.status, a.created_date, a.due_date
FROM fact_action_followup f JOIN dim_action a USING (action_id);

CREATE TABLE agent.organizations AS SELECT * FROM organizations;
CREATE TABLE agent.departments AS SELECT * FROM departments;
CREATE TABLE agent.survey_periods AS SELECT * FROM survey_periods;
CREATE TABLE agent.q12_items AS SELECT * FROM q12_items;
CREATE TABLE agent.decision_history AS SELECT * FROM decision_history;
CREATE TABLE agent.action_library AS SELECT * FROM action_library;
