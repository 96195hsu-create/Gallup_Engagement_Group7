-- SYNTHETIC DATA - for demo purposes only.
-- Cleaned layer v1.0 (spec/cleaned_layer_v1.0.md): the strict schema of data/cleaned/engagement_clean.sqlite.
-- Adapted from data/raw/reference/cleaned_layer_prototype/target_schema.sql: employees.department is removed
-- (decision 9; the department comes from team_id -> teams -> departments), with its two triggers.
PRAGMA foreign_keys = ON;

CREATE TABLE _dataset_metadata (           -- organization_id 'ALL' = applies to the whole database
  organization_id TEXT NOT NULL,
  key             TEXT NOT NULL,
  value           TEXT NOT NULL,
  PRIMARY KEY (organization_id, key));      -- per organization: roster_snapshot_date (extract date), survey_min_tenure_days, ...

-- ============================== org_hr
CREATE TABLE organizations (
  organization_id   TEXT PRIMARY KEY CHECK (organization_id GLOB 'ORG[0-9][0-9][0-9]'),
  organization_name TEXT NOT NULL UNIQUE,
  country           TEXT NOT NULL);

CREATE TABLE departments (
  department_id   TEXT PRIMARY KEY,
  organization_id TEXT NOT NULL REFERENCES organizations(organization_id),
  department_name TEXT NOT NULL,
  department_type TEXT NOT NULL CHECK (department_type IN ('operations','support','administrative')),
  region          TEXT NOT NULL CHECK (region IN ('North','Central','South','Multi-region')),
  UNIQUE (organization_id, department_name));          -- names are unique within one organization

CREATE TABLE teams (
  team_id       TEXT PRIMARY KEY,
  department_id TEXT NOT NULL REFERENCES departments(department_id),
  team_name     TEXT NOT NULL,
  manager_id    TEXT NOT NULL REFERENCES employees(employee_id) DEFERRABLE INITIALLY DEFERRED,   -- CURRENT manager (as of extract)
  region        TEXT NOT NULL CHECK (region IN ('North','Central','South')),
  UNIQUE (department_id, team_name));

CREATE TABLE employees (
  employee_id      TEXT PRIMARY KEY CHECK (employee_id GLOB 'EMP[0-9][0-9][0-9][0-9][0-9][0-9]'),
  team_id          TEXT NOT NULL REFERENCES teams(team_id),
  age_band         TEXT NOT NULL CHECK (age_band IN ('18-29','30-39','40-49','50-59','60+')),
  tenure_band      TEXT NOT NULL CHECK (tenure_band IN ('<1 year','1-3 years','4-7 years','8-12 years','13+ years')),
  manager_level    TEXT NOT NULL CHECK (manager_level IN ('individual_contributor','supervisor','manager')),
  work_arrangement TEXT NOT NULL CHECK (work_arrangement IN ('onsite','hybrid','remote')),
  hire_year        INTEGER NOT NULL CHECK (typeof(hire_year) = 'integer' AND hire_year BETWEEN 1960 AND 2026),
  active_status    TEXT NOT NULL CHECK (active_status IN ('active','leave','departed')),
  termination_date TEXT CHECK (termination_date IS NULL OR date(termination_date) = termination_date),
  CHECK ((active_status = 'departed') = (termination_date IS NOT NULL)),
  CHECK (termination_date IS NULL OR CAST(substr(termination_date, 1, 4) AS INTEGER) >= hire_year));

-- who managed which team, and when (start_date NULL = already the manager when the roster window began)
CREATE TABLE manager_assignments (
  assignment_id TEXT PRIMARY KEY,
  team_id       TEXT NOT NULL REFERENCES teams(team_id),
  employee_id   TEXT NOT NULL REFERENCES employees(employee_id),
  start_date    TEXT CHECK (start_date IS NULL OR date(start_date) = start_date),
  end_date      TEXT CHECK (end_date IS NULL OR date(end_date) = end_date),
  CHECK (start_date IS NULL OR end_date IS NULL OR end_date > start_date));

-- ============================== survey
CREATE TABLE survey_periods (                           -- each organization has its own survey calendar
  organization_id  TEXT NOT NULL REFERENCES organizations(organization_id),
  survey_period    TEXT NOT NULL CHECK (survey_period GLOB '[0-9][0-9][0-9][0-9]-Annual'),
  fielding_start   TEXT NOT NULL CHECK (date(fielding_start) = fielding_start),
  fielding_end     TEXT NOT NULL CHECK (date(fielding_end) = fielding_end),
  results_released TEXT NOT NULL CHECK (date(results_released) = results_released),
  CHECK (fielding_start < fielding_end AND fielding_end < results_released),
  PRIMARY KEY (organization_id, survey_period));

CREATE TABLE q12_items (                                -- codebook shipped with the survey export
  item_id         TEXT PRIMARY KEY,
  item_label      TEXT NOT NULL,
  hierarchy_level TEXT NOT NULL CHECK (hierarchy_level IN ('Basic Needs','Individual','Teamwork','Growth','Overall (not part of Q12)')),
  item_text       TEXT NOT NULL);

CREATE TABLE survey_participation (                     -- vendor invitation summary
  survey_period  TEXT NOT NULL,                 -- must be a survey of the team's organization (trigger)
  team_id        TEXT NOT NULL REFERENCES teams(team_id),
  team_fielding_start TEXT NOT NULL CHECK (date(team_fielding_start) = team_fielding_start),   -- this team's own window;
  team_fielding_end   TEXT NOT NULL CHECK (date(team_fielding_end) = team_fielding_end),       -- must lie inside the survey's window (trigger)
  eligible_count INTEGER NOT NULL CHECK (typeof(eligible_count) = 'integer' AND eligible_count >= 0),
  response_count INTEGER NOT NULL CHECK (typeof(response_count) = 'integer' AND response_count BETWEEN 0 AND eligible_count),
  CHECK (team_fielding_start < team_fielding_end),
  PRIMARY KEY (survey_period, team_id));

CREATE TABLE survey_responses (
  response_id   TEXT PRIMARY KEY CHECK (response_id GLOB 'R[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'),
  survey_period TEXT NOT NULL,
  team_id       TEXT NOT NULL REFERENCES teams(team_id),
  department    TEXT NOT NULL,                  -- department AT SURVEY TIME, as exported by the survey platform
  age_band      TEXT NOT NULL CHECK (age_band IN ('18-29','30-39','40-49','50-59','60+')),
  tenure_band   TEXT NOT NULL CHECK (tenure_band IN ('<1 year','1-3 years','4-7 years','8-12 years','13+ years')),
  Q01 INTEGER CHECK (Q01 IS NULL OR (typeof(Q01) = 'integer' AND Q01 BETWEEN 1 AND 5)),
  Q02 INTEGER CHECK (Q02 IS NULL OR (typeof(Q02) = 'integer' AND Q02 BETWEEN 1 AND 5)),
  Q03 INTEGER CHECK (Q03 IS NULL OR (typeof(Q03) = 'integer' AND Q03 BETWEEN 1 AND 5)),
  Q04 INTEGER CHECK (Q04 IS NULL OR (typeof(Q04) = 'integer' AND Q04 BETWEEN 1 AND 5)),
  Q05 INTEGER CHECK (Q05 IS NULL OR (typeof(Q05) = 'integer' AND Q05 BETWEEN 1 AND 5)),
  Q06 INTEGER CHECK (Q06 IS NULL OR (typeof(Q06) = 'integer' AND Q06 BETWEEN 1 AND 5)),
  Q07 INTEGER CHECK (Q07 IS NULL OR (typeof(Q07) = 'integer' AND Q07 BETWEEN 1 AND 5)),
  Q08 INTEGER CHECK (Q08 IS NULL OR (typeof(Q08) = 'integer' AND Q08 BETWEEN 1 AND 5)),
  Q09 INTEGER CHECK (Q09 IS NULL OR (typeof(Q09) = 'integer' AND Q09 BETWEEN 1 AND 5)),
  Q10 INTEGER CHECK (Q10 IS NULL OR (typeof(Q10) = 'integer' AND Q10 BETWEEN 1 AND 5)),
  Q11 INTEGER CHECK (Q11 IS NULL OR (typeof(Q11) = 'integer' AND Q11 BETWEEN 1 AND 5)),
  Q12 INTEGER CHECK (Q12 IS NULL OR (typeof(Q12) = 'integer' AND Q12 BETWEEN 1 AND 5)),
  overall_satisfaction REAL CHECK (overall_satisfaction IS NULL OR overall_satisfaction IN (1, 2, 3, 4, 5)),
  response_status TEXT NOT NULL CHECK (response_status IN ('complete','partial')),
  -- complete = all 12 items answered; partial = at least one missing but at least one answered
  CHECK ((response_status = 'complete') = (Q01 IS NOT NULL AND Q02 IS NOT NULL AND Q03 IS NOT NULL AND Q04 IS NOT NULL AND Q05 IS NOT NULL AND Q06 IS NOT NULL AND Q07 IS NOT NULL AND Q08 IS NOT NULL AND Q09 IS NOT NULL AND Q10 IS NOT NULL AND Q11 IS NOT NULL AND Q12 IS NOT NULL)),
  CHECK (Q01 IS NOT NULL OR Q02 IS NOT NULL OR Q03 IS NOT NULL OR Q04 IS NOT NULL OR Q05 IS NOT NULL OR Q06 IS NOT NULL OR Q07 IS NOT NULL OR Q08 IS NOT NULL OR Q09 IS NOT NULL OR Q10 IS NOT NULL OR Q11 IS NOT NULL OR Q12 IS NOT NULL),
  FOREIGN KEY (survey_period, team_id) REFERENCES survey_participation(survey_period, team_id));
CREATE INDEX idx_resp_team_period ON survey_responses(team_id, survey_period);

-- ============================== business
CREATE TABLE business_outcomes (
  outcome_id                TEXT PRIMARY KEY,
  team_id                   TEXT NOT NULL REFERENCES teams(team_id),
  survey_period             TEXT NOT NULL,       -- must be a survey of the team's organization (trigger)
  measured_from             TEXT NOT NULL CHECK (date(measured_from) = measured_from),   -- first day counted (inclusive)
  measured_to               TEXT NOT NULL CHECK (date(measured_to) = measured_to AND measured_to > measured_from),   -- last day counted (inclusive) = that survey's fielding_end
  customer_experience_score REAL CHECK (customer_experience_score IS NULL OR customer_experience_score BETWEEN 0 AND 100),
  turnover_rate             REAL NOT NULL CHECK (typeof(turnover_rate) IN ('real','integer') AND turnover_rate BETWEEN 0 AND 3),
  absenteeism_rate          REAL NOT NULL CHECK (typeof(absenteeism_rate) IN ('real','integer') AND absenteeism_rate BETWEEN 0 AND 1),
  quality_score             REAL NOT NULL CHECK (typeof(quality_score) IN ('real','integer') AND quality_score BETWEEN 0 AND 100),
  -- v3.5: four more KPIs; blank where the KPI does not apply to the team, never 0
  productivity_rate         REAL CHECK (productivity_rate IS NULL OR productivity_rate >= 0),
  safety_incident_rate      REAL CHECK (safety_incident_rate IS NULL OR safety_incident_rate >= 0),
  gross_margin_rate         REAL CHECK (gross_margin_rate IS NULL OR gross_margin_rate BETWEEN -1 AND 1),
  shrinkage_rate            REAL CHECK (shrinkage_rate IS NULL OR shrinkage_rate BETWEEN 0 AND 1),
  UNIQUE (team_id, survey_period));

-- ============================== decisions
CREATE TABLE action_library (
  action_library_id TEXT PRIMARY KEY,
  issue_focus       TEXT NOT NULL CHECK (issue_focus GLOB 'Q[01][0-9]') REFERENCES q12_items(item_id),
  action_type       TEXT NOT NULL CHECK (action_type IN ('clarity','resource','workflow','recognition','development','coaching','communication')),
  recommendation    TEXT NOT NULL,
  rationale         TEXT NOT NULL,
  risk_level        TEXT NOT NULL CHECK (risk_level IN ('low','medium','high')));

CREATE TABLE management_actions (
  action_id        TEXT PRIMARY KEY,
  team_id          TEXT NOT NULL REFERENCES teams(team_id),
  issue_focus      TEXT NOT NULL CHECK (issue_focus GLOB 'Q[01][0-9]') REFERENCES q12_items(item_id),
  action_type      TEXT NOT NULL CHECK (action_type IN ('clarity','resource','workflow','recognition','development','coaching','communication')),
  action_title     TEXT NOT NULL,
  owner            TEXT NOT NULL CHECK (owner IN ('Team manager','Team lead','Department head','HR business partner','L&D partner')),
  due_date         TEXT NOT NULL CHECK (date(due_date) = due_date),
  status           TEXT NOT NULL CHECK (status IN ('planned','in_progress','complete')),
  expected_outcome TEXT,
  created_at       TEXT NOT NULL CHECK (datetime(created_at) = created_at),
  CHECK (due_date > substr(created_at, 1, 10)));

CREATE TABLE action_followups (
  followup_id          TEXT PRIMARY KEY,
  action_id            TEXT NOT NULL REFERENCES management_actions(action_id),
  followup_date        TEXT NOT NULL CHECK (date(followup_date) = followup_date),
  outcome_status       TEXT NOT NULL CHECK (outcome_status IN ('improved','stable','worsened','unclear')),
  qualitative_feedback TEXT);                          -- score_delta: see v_action_followups (sql/views.sql)

CREATE TABLE decision_history (
  decision_id        TEXT PRIMARY KEY,
  team_id            TEXT NOT NULL REFERENCES teams(team_id),
  action_id          TEXT REFERENCES management_actions(action_id),   -- NULL for decisions without a logged action (2021-2023 history, manager changes)
  decision_date      TEXT NOT NULL CHECK (date(decision_date) = decision_date),
  issue_focus        TEXT CHECK (issue_focus GLOB 'Q[01][0-9]') REFERENCES q12_items(item_id),
  summary            TEXT NOT NULL,
  intervention       TEXT NOT NULL,
  outcome_assessment TEXT NOT NULL CHECK (outcome_assessment IN ('positive','neutral','negative')),
  notes              TEXT);

-- ============================== cross-table rules (CHECK cannot look at other tables)
-- survey department = department at survey time, so it may differ from today's team mapping after a reorganization;
-- it must still be a department of the team's own organization
CREATE TRIGGER trg_resp_department_ins BEFORE INSERT ON survey_responses
WHEN NOT EXISTS (SELECT 1 FROM departments d WHERE d.department_name = NEW.department AND d.organization_id =
     (SELECT d2.organization_id FROM teams t JOIN departments d2 USING (department_id) WHERE t.team_id = NEW.team_id))
BEGIN SELECT RAISE(ABORT, 'survey_responses.department must be a department of the team''s organization'); END;
CREATE TRIGGER trg_resp_department_upd BEFORE UPDATE OF department, team_id ON survey_responses
WHEN NOT EXISTS (SELECT 1 FROM departments d WHERE d.department_name = NEW.department AND d.organization_id =
     (SELECT d2.organization_id FROM teams t JOIN departments d2 USING (department_id) WHERE t.team_id = NEW.team_id))
BEGIN SELECT RAISE(ABORT, 'survey_responses.department must be a department of the team''s organization'); END;

-- survey_period must be a survey of the team's own organization (replaces a plain FK, since survey_periods is per organization)
CREATE TRIGGER trg_part_period_ins BEFORE INSERT ON survey_participation
WHEN NOT EXISTS (SELECT 1 FROM survey_periods sp JOIN departments d ON d.organization_id = sp.organization_id
                 JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND sp.survey_period = NEW.survey_period
                 AND NEW.team_fielding_start >= sp.fielding_start AND NEW.team_fielding_end <= sp.fielding_end)
BEGIN SELECT RAISE(ABORT, 'survey_period must be a survey of this team''s organization, and the team window must lie inside it'); END;
CREATE TRIGGER trg_part_period_upd BEFORE UPDATE OF survey_period, team_id, team_fielding_start, team_fielding_end ON survey_participation
WHEN NOT EXISTS (SELECT 1 FROM survey_periods sp JOIN departments d ON d.organization_id = sp.organization_id
                 JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND sp.survey_period = NEW.survey_period
                 AND NEW.team_fielding_start >= sp.fielding_start AND NEW.team_fielding_end <= sp.fielding_end)
BEGIN SELECT RAISE(ABORT, 'survey_period must be a survey of this team''s organization, and the team window must lie inside it'); END;

-- teams.manager_id must be an active manager of that team (checked from both sides, whatever the load order)
CREATE TRIGGER trg_team_manager_ins BEFORE INSERT ON teams
WHEN EXISTS (SELECT 1 FROM employees WHERE employee_id = NEW.manager_id)
 AND NOT EXISTS (SELECT 1 FROM employees WHERE employee_id = NEW.manager_id AND team_id = NEW.team_id AND manager_level = 'manager' AND active_status = 'active')
BEGIN SELECT RAISE(ABORT, 'manager_id must be an active manager of this team'); END;
CREATE TRIGGER trg_team_manager_upd BEFORE UPDATE OF manager_id ON teams
WHEN NOT EXISTS (SELECT 1 FROM employees WHERE employee_id = NEW.manager_id AND team_id = NEW.team_id AND manager_level = 'manager' AND active_status = 'active')
BEGIN SELECT RAISE(ABORT, 'manager_id must be an active manager of this team'); END;
CREATE TRIGGER trg_manager_emp_ins BEFORE INSERT ON employees
WHEN EXISTS (SELECT 1 FROM teams WHERE manager_id = NEW.employee_id
             AND (team_id <> NEW.team_id OR NEW.manager_level <> 'manager' OR NEW.active_status <> 'active'))
BEGIN SELECT RAISE(ABORT, 'a team manager must be an active manager of that team'); END;
CREATE TRIGGER trg_manager_emp_upd BEFORE UPDATE OF team_id, manager_level, active_status ON employees
WHEN EXISTS (SELECT 1 FROM teams WHERE manager_id = NEW.employee_id
             AND (team_id <> NEW.team_id OR NEW.manager_level <> 'manager' OR NEW.active_status <> 'active'))
BEGIN SELECT RAISE(ABORT, 'a team manager must be an active manager of that team'); END;

-- action status must agree with the due date on the snapshot date
CREATE TRIGGER trg_action_status_ins BEFORE INSERT ON management_actions
WHEN (NEW.status = 'complete' AND NEW.due_date > (SELECT m.value FROM _dataset_metadata m JOIN departments d ON d.organization_id = m.organization_id JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND m.key = 'roster_snapshot_date'))
  OR (NEW.status = 'planned'  AND NEW.due_date < (SELECT m.value FROM _dataset_metadata m JOIN departments d ON d.organization_id = m.organization_id JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND m.key = 'roster_snapshot_date'))
BEGIN SELECT RAISE(ABORT, 'complete needs a past due date; planned needs a future due date'); END;
CREATE TRIGGER trg_action_status_upd BEFORE UPDATE OF status, due_date ON management_actions
WHEN (NEW.status = 'complete' AND NEW.due_date > (SELECT m.value FROM _dataset_metadata m JOIN departments d ON d.organization_id = m.organization_id JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND m.key = 'roster_snapshot_date'))
  OR (NEW.status = 'planned'  AND NEW.due_date < (SELECT m.value FROM _dataset_metadata m JOIN departments d ON d.organization_id = m.organization_id JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND m.key = 'roster_snapshot_date'))
BEGIN SELECT RAISE(ABORT, 'complete needs a past due date; planned needs a future due date'); END;

-- business outcome period must end on its survey's fielding close
-- (also guarantees the survey_period exists for the team's organization)
CREATE TRIGGER trg_outcome_period_ins BEFORE INSERT ON business_outcomes
WHEN NEW.measured_to IS NOT (SELECT sp.fielding_end FROM survey_periods sp JOIN departments d ON d.organization_id = sp.organization_id
     JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND sp.survey_period = NEW.survey_period)
BEGIN SELECT RAISE(ABORT, 'business_outcomes.measured_to must equal the fielding_end of that survey of the team''s organization'); END;
CREATE TRIGGER trg_outcome_period_upd BEFORE UPDATE OF measured_to, survey_period, team_id ON business_outcomes
WHEN NEW.measured_to IS NOT (SELECT sp.fielding_end FROM survey_periods sp JOIN departments d ON d.organization_id = sp.organization_id
     JOIN teams t ON t.department_id = d.department_id WHERE t.team_id = NEW.team_id AND sp.survey_period = NEW.survey_period)
BEGIN SELECT RAISE(ABORT, 'business_outcomes.measured_to must equal the fielding_end of that survey of the team''s organization'); END;

-- manager history: the open assignment (end_date NULL) of a team must be its current manager
CREATE TRIGGER trg_assignment_ins BEFORE INSERT ON manager_assignments
WHEN NEW.end_date IS NULL AND NEW.employee_id IS NOT (SELECT manager_id FROM teams WHERE team_id = NEW.team_id)
BEGIN SELECT RAISE(ABORT, 'an open manager assignment must match teams.manager_id'); END;
CREATE TRIGGER trg_assignment_upd BEFORE UPDATE ON manager_assignments
WHEN NEW.end_date IS NULL AND NEW.employee_id IS NOT (SELECT manager_id FROM teams WHERE team_id = NEW.team_id)
BEGIN SELECT RAISE(ABORT, 'an open manager assignment must match teams.manager_id'); END;
-- a decision linked to an action must be the same team, item and date as that action
CREATE TRIGGER trg_decision_action_ins BEFORE INSERT ON decision_history
WHEN NEW.action_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM management_actions a WHERE a.action_id = NEW.action_id
  AND a.team_id = NEW.team_id AND a.issue_focus IS NEW.issue_focus AND substr(a.created_at, 1, 10) = NEW.decision_date)
BEGIN SELECT RAISE(ABORT, 'decision_history.action_id must point to an action of the same team, item and date'); END;
CREATE TRIGGER trg_decision_action_upd BEFORE UPDATE OF action_id, team_id, issue_focus, decision_date ON decision_history
WHEN NEW.action_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM management_actions a WHERE a.action_id = NEW.action_id
  AND a.team_id = NEW.team_id AND a.issue_focus IS NEW.issue_focus AND substr(a.created_at, 1, 10) = NEW.decision_date)
BEGIN SELECT RAISE(ABORT, 'decision_history.action_id must point to an action of the same team, item and date'); END;
-- follow-ups: after the action was created, never on a planned action
CREATE TRIGGER trg_followup_ins BEFORE INSERT ON action_followups
WHEN NEW.followup_date <= (SELECT substr(created_at, 1, 10) FROM management_actions WHERE action_id = NEW.action_id)
  OR (SELECT status FROM management_actions WHERE action_id = NEW.action_id) = 'planned'
BEGIN SELECT RAISE(ABORT, 'follow-up must be after the action was created and not on a planned action'); END;
CREATE TRIGGER trg_followup_upd BEFORE UPDATE OF followup_date, action_id ON action_followups
WHEN NEW.followup_date <= (SELECT substr(created_at, 1, 10) FROM management_actions WHERE action_id = NEW.action_id)
  OR (SELECT status FROM management_actions WHERE action_id = NEW.action_id) = 'planned'
BEGIN SELECT RAISE(ABORT, 'follow-up must be after the action was created and not on a planned action'); END;
