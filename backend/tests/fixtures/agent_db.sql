-- SYNTHETIC test data. A tiny agent.db in the SPEC v1.7 3.4 tables (with team_id), for the chat tests.
-- T006 is the session team; T099 is another team whose rows must never reach the sandbox.
-- T006's 2024 survey has 3 respondents (below MIN_N): the sandbox must drop that year and the 2025 changes.
CREATE TABLE item_scores (team_id, year, item_id, level, short_name, mean, change_vs_prev, percentile, respondents,
                          mean_rank, percentile_rank, combined_rank, picked_this_cycle);
CREATE TABLE level_scores (team_id, year, level, mean);
CREATE TABLE overall (team_id, year, overall_mean, overall_percentile, respondents, response_rate);
CREATE TABLE kpis (team_id, year, metric, value, direction);
CREATE TABLE commitments (team_id, cycle, item_id, action_text, status, due_date, assigned);
CREATE TABLE history (team_id, cycle, item_id, decision_summary, date, follow_up_label);

INSERT INTO overall VALUES
  ('T006', 2024, 3.5, 40, 3, 0.25),
  ('T006', 2025, 3.8166666666666667, 64, 11, 0.9166666666666666),
  ('T006', 2026, 3.9308333333333335, 71, 12, 0.8571428571428571),
  ('T099', 2026, 2.5, 5, 9, 0.9);

INSERT INTO item_scores VALUES
  ('T006', 2024, 'Q02', 'Basic Needs', 'Materials and equipment', 4.0, NULL, 70, 3, NULL, NULL, NULL, NULL),
  ('T006', 2025, 'Q01', 'Basic Needs', 'Expectations', 4.0909090909090909, 0.0909, 70, 11, 2.0, 3.0, 2.5, NULL),
  ('T006', 2025, 'Q02', 'Basic Needs', 'Materials and equipment', 3.8181818181818183, -0.1818, 52, 11, 5.0, 6.0, 5.5, NULL),
  ('T006', 2025, 'Q07', 'Teamwork', 'Opinions count', 3.5454545454545454, NULL, 30, 11, 9.0, 9.0, 9.0, NULL),
  ('T006', 2026, 'Q00', NULL, 'Overall satisfaction', 3.9166666666666665, 0.1, 60, 12, NULL, NULL, NULL, NULL),
  ('T006', 2026, 'Q01', 'Basic Needs', 'Expectations', 4.166666666666667, 0.07575757575757569, 74, 12, 2.0, 4.0, 3.0, NULL),
  ('T006', 2026, 'Q02', 'Basic Needs', 'Materials and equipment', 3.5833333333333335, -0.23484848484848486, 37, 12, 10.0, 10.0, 10.0, 'opportunity'),
  ('T006', 2026, 'Q03', 'Individual Contribution', 'Opportunity to do what I do best', 4.0, NULL, 66, 12, 4.0, 5.0, 4.5, NULL),
  ('T006', 2026, 'Q07', 'Teamwork', 'Opinions count', 3.4166666666666665, -0.12878787878787878, 23, 12, 11.0, 12.0, 11.5, 'opportunity'),
  ('T006', 2026, 'Q12', 'Growth', 'Learn and grow', 4.333333333333333, 0.2, 83, 12, 1.0, 1.0, 1.0, 'strength'),
  ('T099', 2026, 'Q02', 'Basic Needs', 'Materials and equipment', 1.11, NULL, 1, 9, 12.0, 12.0, 12.0, NULL);

INSERT INTO level_scores VALUES
  ('T006', 2024, 'Basic Needs', 3.9),
  ('T006', 2026, 'Basic Needs', 3.875),
  ('T006', 2026, 'Teamwork', 3.6458333333333335),
  ('T099', 2026, 'Basic Needs', 1.5);

INSERT INTO kpis VALUES
  ('T006', 2024, 'turnover_rate', 0.31, 'lower_is_better'),
  ('T006', 2025, 'turnover_rate', 0.2479, 'lower_is_better'),
  ('T006', 2026, 'turnover_rate', 0.1987, 'lower_is_better'),
  ('T006', 2026, 'customer_experience_score', 71.8, 'higher_is_better'),
  ('T099', 2026, 'turnover_rate', 0.5, 'lower_is_better');

INSERT INTO commitments VALUES
  ('T006', 1, 'Q07', 'Team member will run a short weekly check-in', 'in_progress', '2026-11-14', 'yes'),
  ('T006', 1, 'Q02', 'Order the missing headsets', 'not_started', NULL, 'no');

INSERT INTO history VALUES
  ('T006', NULL, 'Q07', 'Started a buddy program for new hires.', '2022-04', 'improved'),
  ('T099', NULL, 'Q02', 'Enterprise Sales reorganised its desks.', '2023-01', 'stable');
