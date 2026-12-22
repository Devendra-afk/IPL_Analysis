-- =============================================================================
-- 01_data_audit.sql
-- Empirical Data Quality, Coverage Gaps & Reconciliation Checks (MySQL 8.0)
-- =============================================================================

USE ipl_analysis;

-- 1. Table row-count summary
SELECT 'dim_season' AS table_name, COUNT(*) AS row_count FROM dim_season
UNION ALL SELECT 'dim_team', COUNT(*) FROM dim_team
UNION ALL SELECT 'dim_venue', COUNT(*) FROM dim_venue
UNION ALL SELECT 'dim_player', COUNT(*) FROM dim_player
UNION ALL SELECT 'dim_match', COUNT(*) FROM dim_match
UNION ALL SELECT 'fact_deliveries', COUNT(*) FROM fact_deliveries;

-- 2. Match coverage matrix (ball-by-ball vs metadata availability)
SELECT
    has_ball_by_ball,
    has_metadata,
    COUNT(*) AS match_count,
    MIN(season_key) AS min_season,
    MAX(season_key) AS max_season
FROM dim_match
GROUP BY has_ball_by_ball, has_metadata
ORDER BY has_ball_by_ball DESC, has_metadata DESC;

-- 3. Runs & Wickets integrity reconciliation
SELECT
    SUM(runs_from_ball)                      AS total_runs,
    SUM(batter_runs) + SUM(extra_runs)       AS batter_plus_extra,
    SUM(runs_from_ball) - (SUM(batter_runs) + SUM(extra_runs)) AS run_variance,
    SUM(is_wicket)                           AS total_wickets,
    SUM(is_bowler_wicket)                    AS bowler_credited_wickets,
    SUM(is_non_bowler_wicket)                AS non_bowler_wickets,
    SUM(is_wicket) - (SUM(is_bowler_wicket) + SUM(is_non_bowler_wicket)) AS wicket_variance
FROM fact_deliveries;

-- 4. Orphan key checks (expect 0 rows for every check)
SELECT 'orphan_match' AS check_name, COUNT(*) AS bad_rows
FROM fact_deliveries f
LEFT JOIN dim_match m ON f.match_id = m.match_id
WHERE m.match_id IS NULL
UNION ALL
SELECT 'orphan_batter', COUNT(*)
FROM fact_deliveries f
LEFT JOIN dim_player p ON f.batter_key = p.player_key
WHERE p.player_key IS NULL
UNION ALL
SELECT 'orphan_bowler', COUNT(*)
FROM fact_deliveries f
LEFT JOIN dim_player p ON f.bowler_key = p.player_key
WHERE p.player_key IS NULL;

-- 5. List all 18 metadata-only matches (Super Overs & No-Results, 2008-2022)
SELECT
    match_id,
    match_date,
    season_key,
    team1,
    team2,
    won_by,
    is_super_over,
    is_no_result,
    winner
FROM dim_match
WHERE has_ball_by_ball = 0
ORDER BY match_date;

-- 6. List DLS / target-revised matches where Target Score != Inn1 Runs + 1
SELECT
    match_id,
    match_date,
    season_key,
    bat_first,
    bat_second,
    inn1_total_runs,
    target_score,
    target_score - (inn1_total_runs + 1) AS target_adjustment,
    method
FROM dim_match
WHERE is_target_mismatch = 1
ORDER BY match_date;

-- 7. Quantify Tutorial Bug: Delivery-Grain vs Match-Grain Chasing Win %
SELECT
    'WRONG: Delivery Grain (tutorial)' AS metric,
    ROUND(100.0 * SUM(m.chased_successfully) / COUNT(*), 2) AS chasing_win_pct,
    COUNT(*) AS denominator_rows
FROM fact_deliveries f
JOIN dim_match m ON f.match_id = m.match_id
UNION ALL
SELECT
    'CORRECT: Match Grain' AS metric,
    ROUND(100.0 * SUM(chased_successfully) / COUNT(*), 2) AS chasing_win_pct,
    COUNT(*) AS denominator_rows
FROM dim_match
WHERE has_ball_by_ball = 1;
