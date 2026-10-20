-- data/app.db schema (SPEC 3.1 with the Demo 0 profile).
-- ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.
-- The app database holds NO individual employee or respondent rows:
-- survey data is stored only as team-level answer counts.

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------- reference data
CREATE TABLE teams (
    team_id         TEXT PRIMARY KEY,
    team_name       TEXT NOT NULL,
    department_name TEXT NOT NULL,
    department_type TEXT NOT NULL,
    region          TEXT,
    manager_name    TEXT NOT NULL,      -- DEMO PROFILE: "Demo Manager" for every team
    headcount       INTEGER NOT NULL    -- current active + on leave (team-level count)
);

CREATE TABLE q12_items (
    item_id        TEXT PRIMARY KEY,    -- Q00..Q12
    item_label     TEXT NOT NULL,
    level          TEXT,                -- basic | individual | teamwork | growth | NULL (Q00)
    manager_driven INTEGER NOT NULL,
    item_text      TEXT NOT NULL        -- verbatim Gallup text (course use only)
);

CREATE TABLE surveys (
    survey_id         TEXT PRIMARY KEY, -- e.g. 2026-Annual
    date              TEXT NOT NULL,    -- results_released (DEMO PROFILE)
    fielding_start    TEXT NOT NULL,
    fielding_end      TEXT NOT NULL
);

CREATE TABLE team_survey (
    team_id        TEXT NOT NULL REFERENCES teams(team_id),
    survey_id      TEXT NOT NULL REFERENCES surveys(survey_id),
    eligible_count INTEGER NOT NULL,
    n_respondents  INTEGER NOT NULL,
    PRIMARY KEY (team_id, survey_id)
);

CREATE TABLE item_counts (
    team_id   TEXT NOT NULL,
    survey_id TEXT NOT NULL,
    item_id   TEXT NOT NULL REFERENCES q12_items(item_id),
    c1 INTEGER NOT NULL, c2 INTEGER NOT NULL, c3 INTEGER NOT NULL,
    c4 INTEGER NOT NULL, c5 INTEGER NOT NULL,
    PRIMARY KEY (team_id, survey_id, item_id),
    FOREIGN KEY (team_id, survey_id) REFERENCES team_survey(team_id, survey_id)
);

-- Synthetic Benchmark anchors (DEMO PROFILE: per survey, cross-team distribution)
CREATE TABLE percentile_table (
    item_id    TEXT NOT NULL,           -- Q00..Q12 or OVERALL
    survey_id  TEXT NOT NULL,
    mean       TEXT NOT NULL,           -- Decimal as text
    percentile INTEGER NOT NULL,
    PRIMARY KEY (item_id, survey_id, mean)
);

-- KPI periods (DEMO PROFILE: annual windows instead of quarters)
CREATE TABLE kpi_periods (
    period_id     TEXT PRIMARY KEY,     -- = survey_id
    measured_from TEXT NOT NULL,
    measured_to   TEXT NOT NULL
);

CREATE TABLE kpi_values (
    team_id   TEXT NOT NULL REFERENCES teams(team_id),
    period_id TEXT NOT NULL REFERENCES kpi_periods(period_id),
    metric_id TEXT NOT NULL,
    value     TEXT NOT NULL,            -- Decimal as text; rates stored as fractions
    PRIMARY KEY (team_id, period_id, metric_id)
);

-- Past actions and decisions from the dataset (cleaned; team-level text only)
CREATE TABLE hist_actions (
    action_id TEXT PRIMARY KEY, team_id TEXT NOT NULL, issue_focus TEXT, action_type TEXT,
    action_title TEXT, owner TEXT, due_date TEXT, status TEXT, expected_outcome TEXT, created_at TEXT
);
CREATE TABLE hist_followups (
    followup_id TEXT PRIMARY KEY, action_id TEXT NOT NULL REFERENCES hist_actions(action_id),
    followup_date TEXT, outcome_status TEXT, qualitative_feedback TEXT
);
CREATE TABLE hist_decisions (
    decision_id TEXT PRIMARY KEY, team_id TEXT NOT NULL, action_id TEXT, decision_date TEXT,
    issue_focus TEXT, summary TEXT, intervention TEXT, outcome_assessment TEXT, notes TEXT
);

-- ---------------------------------------------------------------- app state
CREATE TABLE cycles (
    cycle_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id          TEXT NOT NULL REFERENCES teams(team_id),
    cycle_number     INTEGER NOT NULL,
    step             INTEGER NOT NULL DEFAULT 0,
    status           TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'closed')),
    started_on       TEXT NOT NULL,
    closed_on        TEXT,
    next_review_date TEXT,
    review_round     INTEGER NOT NULL DEFAULT 1
);

-- One active cycle per team (SPEC 3.1), even when two first page loads race.
CREATE UNIQUE INDEX one_active_cycle_per_team ON cycles(team_id) WHERE status = 'active';

CREATE TABLE goals (
    goal_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id           INTEGER NOT NULL REFERENCES cycles(cycle_id),
    metric_id          TEXT NOT NULL,
    baseline_period_id TEXT,
    baseline_value     TEXT,
    set_on             TEXT NOT NULL,
    replaced_on        TEXT
);

CREATE TABLE rankings (
    ranking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id   INTEGER NOT NULL REFERENCES cycles(cycle_id),
    survey_id  TEXT NOT NULL,
    json       TEXT NOT NULL,
    created_on TEXT NOT NULL
);

CREATE TABLE drafts (
    draft_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id      INTEGER NOT NULL REFERENCES cycles(cycle_id),
    kind          TEXT NOT NULL,        -- cards | kit | meeting_draft | plan_check_text | review_draft
    review_round  INTEGER,
    version       INTEGER NOT NULL,
    source        TEXT NOT NULL CHECK (source IN ('model', 'fallback', 'manager_edit')),
    based_on_json TEXT,
    json          TEXT NOT NULL,
    needs_review  INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL
);

CREATE TABLE records (
    record_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id           INTEGER NOT NULL REFERENCES cycles(cycle_id),
    kind               TEXT NOT NULL,   -- meeting | plan_check | review | decision
    version            INTEGER NOT NULL,
    json               TEXT NOT NULL,
    frozen_values_json TEXT,
    confirmed_on       TEXT NOT NULL,
    replaced_by        INTEGER REFERENCES records(record_id)
);

CREATE TABLE commitments (
    commitment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id         INTEGER NOT NULL REFERENCES cycles(cycle_id),
    record_id        INTEGER REFERENCES records(record_id),
    text             TEXT NOT NULL,
    owner_name       TEXT NOT NULL,
    owner_is_manager INTEGER NOT NULL,
    due_date         TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done', 'partial', 'not_done')),
    retired          INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE chat_turns (
    turn_id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id TEXT NOT NULL,
    ts      TEXT NOT NULL,
    role    TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    text    TEXT NOT NULL
);

-- Favourite view per team (SPEC v1.5 3.1, task 03 A5). No row = Default view. Item codes and chart names only.
CREATE TABLE team_view_prefs (
    team_id               TEXT PRIMARY KEY REFERENCES teams(team_id),
    favourite_items_json  TEXT NOT NULL,
    favourite_charts_json TEXT NOT NULL
);

CREATE TABLE ui_events (
    event_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           TEXT NOT NULL,
    team_id      TEXT,
    cycle_id     INTEGER,
    screen       TEXT,
    action       TEXT NOT NULL,
    payload_json TEXT
);

CREATE TABLE agent_calls (
    call_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    ts                  TEXT NOT NULL,
    team_id             TEXT,
    agent               TEXT NOT NULL,
    mode                TEXT NOT NULL,
    prompt_version      TEXT,
    deployment          TEXT,
    input_json          TEXT,
    tool_calls_json     TEXT,
    retrieved_chunk_ids TEXT,
    output_json         TEXT,
    guard_result_json   TEXT,
    cache_hit           INTEGER NOT NULL DEFAULT 0,
    latency_ms          INTEGER
);

CREATE TABLE llm_cache (
    key         TEXT PRIMARY KEY,
    output_json TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
