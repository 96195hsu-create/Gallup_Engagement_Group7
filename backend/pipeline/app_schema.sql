-- data/app.db schema (SPEC v1.7 3.1).
-- ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.
-- The app database holds NO individual employee or respondent rows, age or tenure:
-- survey data is stored only as team-level answer counts. Means are computed, never stored.
-- Agents never read this file; their tools read data/agent.db (pipeline/build_agent_db.py, SPEC 3.4).

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------- reference data (written by build_app_db.py)
CREATE TABLE teams (
    team_id         TEXT PRIMARY KEY,
    team_name       TEXT NOT NULL,
    headcount       INTEGER NOT NULL,   -- current active + on leave (team-level count)
    department      TEXT NOT NULL,
    department_type TEXT NOT NULL,
    region          TEXT
    -- SPEC's manager_id is left out: it is an employee id (spec/OPEN_ITEMS.md #46). The manager is the
    -- team_members row with is_manager = 1.
);

-- Team member list. Kept by the manager; never in agent.db, never sent to a model.
CREATE TABLE team_members (
    member_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id      TEXT NOT NULL REFERENCES teams(team_id),
    display_name TEXT NOT NULL,
    is_manager   INTEGER NOT NULL DEFAULT 0,
    active       INTEGER NOT NULL DEFAULT 1
);
CREATE UNIQUE INDEX one_manager_per_team ON team_members(team_id) WHERE is_manager = 1;

CREATE TABLE items (
    item_id        TEXT PRIMARY KEY,    -- Q00..Q12
    text           TEXT NOT NULL,       -- verbatim Gallup text (course use only)
    short_name     TEXT NOT NULL,
    level          TEXT,                -- basic | individual | teamwork | growth | NULL (Q00)
    manager_driven INTEGER NOT NULL
);

CREATE TABLE surveys (
    survey_id TEXT PRIMARY KEY,         -- e.g. 2026-Annual
    year      INTEGER NOT NULL UNIQUE,
    date      TEXT NOT NULL             -- results released (DEMO PROFILE)
);

CREATE TABLE team_survey (
    team_id       TEXT NOT NULL REFERENCES teams(team_id),
    survey_id     TEXT NOT NULL REFERENCES surveys(survey_id),
    n_respondents INTEGER NOT NULL,     -- MIN_N is compared with this (team decision 2026-10-22, OPEN_ITEMS #30)
    n_eligible    INTEGER NOT NULL,     -- team size; response rate = n_respondents / n_eligible
    PRIMARY KEY (team_id, survey_id)
);

CREATE TABLE item_counts (
    team_id   TEXT NOT NULL,
    survey_id TEXT NOT NULL,
    item_id   TEXT NOT NULL REFERENCES items(item_id),
    c1 INTEGER NOT NULL, c2 INTEGER NOT NULL, c3 INTEGER NOT NULL,
    c4 INTEGER NOT NULL, c5 INTEGER NOT NULL,
    PRIMARY KEY (team_id, survey_id, item_id),
    FOREIGN KEY (team_id, survey_id) REFERENCES team_survey(team_id, survey_id)
);

-- Synthetic Benchmark (SPEC 4.5): one row per reportable team, survey and item (Q00..Q12, OVERALL)
CREATE TABLE benchmarks (
    survey_id  TEXT NOT NULL,
    item_id    TEXT NOT NULL,
    team_id    TEXT NOT NULL,
    percentile INTEGER NOT NULL,
    PRIMARY KEY (survey_id, item_id, team_id),
    FOREIGN KEY (team_id, survey_id) REFERENCES team_survey(team_id, survey_id)
);

-- Business years (SPEC 2.2): a year is available on date D when available_on <= D
CREATE TABLE business_years (
    year         INTEGER PRIMARY KEY,
    available_on TEXT NOT NULL          -- that year's survey date
);

CREATE TABLE kpi_values (
    team_id   TEXT NOT NULL REFERENCES teams(team_id),
    year      INTEGER NOT NULL REFERENCES business_years(year),
    metric_id TEXT NOT NULL,
    value     TEXT NOT NULL,            -- Decimal as text; rates stored as fractions. No row = does not apply
    PRIMARY KEY (team_id, year, metric_id)
);

-- The dataset's decisions from before the app (SPEC 3.1, 3.3). Read-only.
CREATE TABLE earlier_actions (
    action_id          TEXT PRIMARY KEY,    -- the dataset's decision id
    team_id            TEXT NOT NULL REFERENCES teams(team_id),
    item_id            TEXT,
    decided_on         TEXT NOT NULL,
    what_was_done      TEXT NOT NULL,
    owner_role         TEXT,                -- as written in the dataset; NULL when no action was logged
    due_date           TEXT,
    status             TEXT,                -- planned | in_progress | complete; NULL when no action was logged
    outcome_assessment TEXT,                -- shown as "Assessment at the time"
    follow_ups_json    TEXT NOT NULL,       -- [{date, outcome_label, note}]
    team_score         TEXT,                -- the dataset's recorded values ("Why chosen"); never in agent.db
    org_average        TEXT,
    situation          TEXT,                -- the dataset's decision text and notes, shown in Decision History
    notes              TEXT                 -- (not SPEC columns, spec/OPEN_ITEMS.md #46); never in agent.db
);

-- ---------------------------------------------------------------- app state
CREATE TABLE rankings (                 -- once per team and survey; shared by every cycle of the team
    ranking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id    TEXT NOT NULL REFERENCES teams(team_id),
    survey_id  TEXT NOT NULL REFERENCES surveys(survey_id),
    json       TEXT NOT NULL,           -- RankingResult
    created_on TEXT NOT NULL,
    UNIQUE (team_id, survey_id)
);

CREATE TABLE cycles (
    cycle_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id             TEXT NOT NULL REFERENCES teams(team_id),
    cycle_number        INTEGER NOT NULL,
    ranking_id          INTEGER REFERENCES rankings(ranking_id),   -- set by Set goal / Use new survey / New focus
    linked_items_json   TEXT NOT NULL DEFAULT '[]',                -- this cycle's items, from the ranking
    focus_item_ids_json TEXT NOT NULL DEFAULT '[]',                -- 1 to 3 after "Confirm meeting record"
    step                INTEGER NOT NULL DEFAULT 0,                -- Demo 0 numbering (spec/OPEN_ITEMS.md #46)
    status              TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'closed')),
    close_reason        TEXT,
    started_on          TEXT NOT NULL,
    closed_on           TEXT,
    next_review_date    TEXT,
    review_round        INTEGER NOT NULL DEFAULT 1,
    review_opened       INTEGER NOT NULL DEFAULT 0,                -- step 7 is open (Open the review); task 07
    reopened_from       INTEGER,                                   -- Edit on a confirmed step: the stage Cancel returns to
    deleted_on          TEXT,
    name                TEXT,                                      -- the manager's name for the cycle; NULL: core/cycle_names.label builds one                                      -- Delete this cycle: closed and hidden; its rows stay (AGENTS rule 6)
    owner_reminders_on  INTEGER NOT NULL DEFAULT 1,
    monday_summary_on   INTEGER NOT NULL DEFAULT 1,                -- the weekly summary is on (named before its day could change)
    summary_weekday     INTEGER NOT NULL DEFAULT 0,                -- its day: 0 = Monday ... 6 = Sunday (2026-11-23)
    selected            INTEGER NOT NULL DEFAULT 0                 -- the cycle the manager is looking at (SPEC 15.1 switcher)
);
-- Up to MAX_ACTIVE_CYCLES active cycles per team (SPEC 15.1); state_machine.active_cycle creates the first one.

CREATE TABLE goals (
    goal_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id       INTEGER NOT NULL REFERENCES cycles(cycle_id),
    metric_id      TEXT NOT NULL,
    baseline_year  INTEGER,
    baseline_value TEXT,
    set_on         TEXT NOT NULL,
    replaced_on    TEXT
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
    kind               TEXT NOT NULL,   -- meeting | plan_check | review | decision | cycle_close
    version            INTEGER NOT NULL,
    json               TEXT NOT NULL,
    frozen_values_json TEXT,
    confirmed_on       TEXT NOT NULL,
    replaced_by        INTEGER REFERENCES records(record_id)
);

CREATE TABLE commitments (
    commitment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id         INTEGER NOT NULL REFERENCES cycles(cycle_id),
    record_id        INTEGER REFERENCES records(record_id),        -- NULL until the meeting record is confirmed
    item_id          TEXT NOT NULL REFERENCES items(item_id),      -- one of the cycle's focus items
    text             TEXT NOT NULL,                                -- names already replaced
    owner_member_id  INTEGER REFERENCES team_members(member_id),   -- optional; reminders and plan check only
    owner_is_manager INTEGER NOT NULL DEFAULT 0,
    due_date         TEXT,
    answers_quote    TEXT,
    progress         TEXT NOT NULL DEFAULT 'not_started' CHECK (progress IN ('not_started', 'in_progress', 'done')),
    status           TEXT NOT NULL DEFAULT 'not_started' CHECK (status IN ('not_started', 'in_progress', 'done')),
    retired          INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE carryovers (
    carryover_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    commitment_id INTEGER NOT NULL REFERENCES commitments(commitment_id),
    from_cycle_id INTEGER NOT NULL REFERENCES cycles(cycle_id),
    to_cycle_id   INTEGER REFERENCES cycles(cycle_id),
    choice        TEXT NOT NULL CHECK (choice IN ('bring', 'close_with_reason', 'decide_later')),
    reason        TEXT,
    decided_on    TEXT NOT NULL
);

-- Derived rows, not records: schedule_reminders deletes and regenerates a cycle's rows. Previews only; nothing is sent.
CREATE TABLE reminders (
    reminder_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id      INTEGER NOT NULL REFERENCES cycles(cycle_id),
    commitment_id INTEGER REFERENCES commitments(commitment_id),  -- NULL for the Monday summary
    recipient     TEXT NOT NULL CHECK (recipient IN ('owner', 'manager')),
    kind          TEXT NOT NULL CHECK (kind IN ('due_7d', 'due_1d', 'overdue', 'monday_summary')),
    scheduled_on  TEXT NOT NULL,
    shown         INTEGER NOT NULL DEFAULT 0
);

-- Demo 1 (SPEC 15): empty in Demo 0. Forms store no respondent identity, answer time or order.
CREATE TABLE invites (
    invite_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id     INTEGER NOT NULL REFERENCES cycles(cycle_id),
    meeting_date TEXT, start_time TEXT, length_min INTEGER, location TEXT, message TEXT, sent_on TEXT, replies_json TEXT
);
CREATE TABLE input_forms (
    form_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id       INTEGER NOT NULL REFERENCES cycles(cycle_id),
    opened_on      TEXT, closes_at TEXT, response_count INTEGER, votes_json TEXT, questions_json TEXT
);

-- Favorite view per team (SPEC v1.7 3.1, task 03 A5). No row = Default view. Item codes and chart names only.
CREATE TABLE team_view_prefs (
    team_id              TEXT PRIMARY KEY REFERENCES teams(team_id),
    favorite_items_json  TEXT NOT NULL,
    favorite_charts_json TEXT NOT NULL,
    saved_on             TEXT NOT NULL        -- business date of the Save (core/clock.today())
);

CREATE TABLE chat_turns (                     -- text stored after name replacement
    turn_id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id TEXT NOT NULL,
    ts      TEXT NOT NULL,
    role    TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    text    TEXT NOT NULL,
    screen  TEXT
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

CREATE TABLE agent_calls (                    -- one row per model call, failures too; never the key or endpoint host
    call_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    ts                  TEXT NOT NULL,
    team_id             TEXT,
    agent               TEXT NOT NULL,
    mode                TEXT NOT NULL,
    prompt_version      TEXT,
    deployment          TEXT,
    input_json          TEXT,
    tool_calls_json     TEXT,
    sql_json            TEXT,
    retrieved_chunk_ids TEXT,
    output_json         TEXT,
    guard_result_json   TEXT,
    latency_ms          INTEGER,
    tokens_in           INTEGER,
    tokens_out          INTEGER
);

CREATE TABLE feedback (                       -- the manager's Good / Fine / Bad on AI output (core/feedback.py)
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    team_id     TEXT NOT NULL,
    cycle_id    INTEGER,
    kind        TEXT NOT NULL CHECK (kind IN ('chat', 'cards', 'kit', 'meeting_draft', 'review_draft')),
    ref_id      INTEGER NOT NULL,
    rating      INTEGER NOT NULL CHECK (rating IN (-1, 0, 1)),   -- bad, fine, good
    note        TEXT
);

CREATE TABLE team_checks (                    -- the team's anonymous check at the review (core/team_check.py); counts only
    check_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id       INTEGER NOT NULL,
    review_round   INTEGER NOT NULL,
    opened_on      TEXT NOT NULL,
    response_count INTEGER NOT NULL DEFAULT 0,
    votes_json     TEXT NOT NULL DEFAULT '{}'
);
