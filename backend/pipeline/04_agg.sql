-- SYNTHETIC DATA - for demo purposes only.
-- Cleaned layer v1.0, step 4: team aggregates, stored as tables so everyone gets the same numbers.
-- Definitions (written once, referenced everywhere):
--   item mean   = AVG(score) for one team x year x item; unanswered items are skipped
--   level mean / GrandMean = mean of the item means, each item weighted equally; overall_satisfaction never counts
--   n = survey_participation.response_count; is_reportable = n >= 5 (sub-threshold rows stay, flagged)

CREATE TABLE agg_team_item_means (
  team_id TEXT NOT NULL, organization_id TEXT NOT NULL, survey_period TEXT NOT NULL, item_id TEXT NOT NULL,
  item_mean REAL, item_answers INTEGER NOT NULL, n_respondents INTEGER NOT NULL, is_reportable INTEGER NOT NULL,
  PRIMARY KEY (team_id, survey_period, item_id));
INSERT INTO agg_team_item_means
SELECT p.team_id, p.organization_id, p.survey_period, i.item_id, AVG(a.score), COUNT(a.score), p.response_count, p.is_reportable
FROM fact_team_period p CROSS JOIN dim_q12_item i
LEFT JOIN fact_survey_answer a ON a.team_id = p.team_id AND a.survey_period = p.survey_period
     AND a.organization_id = p.organization_id AND a.item_id = i.item_id
GROUP BY p.team_id, p.survey_period, i.item_id;

CREATE TABLE agg_team_hierarchy_means (
  team_id TEXT NOT NULL, organization_id TEXT NOT NULL, survey_period TEXT NOT NULL,
  hierarchy_level TEXT NOT NULL,   -- Basic Needs, Individual, Teamwork, Growth, GrandMean
  level_mean REAL, n_respondents INTEGER NOT NULL, is_reportable INTEGER NOT NULL,
  PRIMARY KEY (team_id, survey_period, hierarchy_level));
INSERT INTO agg_team_hierarchy_means
SELECT m.team_id, m.organization_id, m.survey_period, i.hierarchy_level, AVG(m.item_mean), m.n_respondents, m.is_reportable
FROM agg_team_item_means m JOIN dim_q12_item i USING (item_id)
GROUP BY m.team_id, m.survey_period, i.hierarchy_level
UNION ALL
SELECT team_id, organization_id, survey_period, 'GrandMean', AVG(item_mean), n_respondents, is_reportable
FROM agg_team_item_means GROUP BY team_id, survey_period;

-- Year t engagement next to year t+1 outcomes ("engagement then results"). No next year -> NULLs, row kept.
CREATE TABLE agg_team_engagement_outcomes (
  team_id TEXT NOT NULL, organization_id TEXT NOT NULL, survey_period TEXT NOT NULL, survey_year INTEGER NOT NULL,
  grand_mean REAL, next_survey_period TEXT, next_customer_experience_score REAL, next_turnover_rate REAL,
  next_absenteeism_rate REAL, next_quality_score REAL, is_reportable INTEGER NOT NULL,
  PRIMARY KEY (team_id, survey_period));
INSERT INTO agg_team_engagement_outcomes
SELECT g.team_id, g.organization_id, g.survey_period, sp.survey_year, g.level_mean, nxt.survey_period,
       nxt.customer_experience_score, nxt.turnover_rate, nxt.absenteeism_rate, nxt.quality_score, g.is_reportable
FROM agg_team_hierarchy_means g
JOIN dim_survey_period sp ON sp.organization_id = g.organization_id AND sp.survey_period = g.survey_period
LEFT JOIN dim_survey_period sp2 ON sp2.organization_id = g.organization_id AND sp2.survey_year = sp.survey_year + 1
LEFT JOIN fact_team_period nxt ON nxt.team_id = g.team_id AND nxt.survey_period = sp2.survey_period
WHERE g.hierarchy_level = 'GrandMean';

-- Current staff (active + leave) per team by age band, tenure band and work arrangement. A count shows only when
-- >= 5; if exactly one category of an attribute would be hidden, the smallest visible one is hidden too, so a
-- hidden count cannot be recovered by subtraction.
CREATE TABLE agg_team_composition (
  team_id TEXT NOT NULL, attribute TEXT NOT NULL, category TEXT NOT NULL, headcount INTEGER, note TEXT NOT NULL,
  PRIMARY KEY (team_id, attribute, category));
INSERT INTO agg_team_composition
WITH c AS (
  SELECT team_id, 'age_band' AS attribute, age_band AS category, COUNT(*) AS n FROM employees WHERE active_status <> 'departed' GROUP BY 1, 3
  UNION ALL
  SELECT team_id, 'tenure_band', tenure_band, COUNT(*) FROM employees WHERE active_status <> 'departed' GROUP BY 1, 3
  UNION ALL
  SELECT team_id, 'work_arrangement', work_arrangement, COUNT(*) FROM employees WHERE active_status <> 'departed' GROUP BY 1, 3
), r AS (
  SELECT c.*, SUM(n < 5) OVER (PARTITION BY team_id, attribute) AS n_small,
         ROW_NUMBER() OVER (PARTITION BY team_id, attribute ORDER BY (n < 5), n, category) AS rk_visible
  FROM c
)
SELECT team_id, attribute, category,
       CASE WHEN n < 5 OR (n_small = 1 AND rk_visible = 1) THEN NULL ELSE n END,
       CASE WHEN n < 5 OR (n_small = 1 AND rk_visible = 1) THEN 'suppressed (fewer than 5, or needed to protect one)' ELSE 'shown' END
FROM r;
