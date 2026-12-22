-- =============================================================================
-- 03_bowling_and_economy.sql
-- Purple Cap (Bowler Wickets Only), Dot Balls, All-Time Bowlers & Phases
-- =============================================================================

USE ipl_analysis;

-- 1. Purple Cap winner per season (excludes run outs, retired hurt/out, etc.)
--    Ties broken by lower economy rate (official IPL convention).
WITH bowler_season AS (
    SELECT
        f.season_key,
        p.player_name AS bowler,
        SUM(f.is_bowler_wicket) AS wickets,
        SUM(f.bowler_runs_conceded) AS runs_conceded,
        SUM(f.is_valid_ball) AS legal_balls,
        ROUND(SUM(f.bowler_runs_conceded) * 6.0 / NULLIF(SUM(f.is_valid_ball), 0), 2) AS economy,
        SUM(f.is_legal_dot_ball) AS legal_dots
    FROM fact_deliveries f
    JOIN dim_player p ON f.bowler_key = p.player_key
    GROUP BY f.season_key, p.player_name
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY season_key
            ORDER BY wickets DESC, economy ASC
        ) AS rn
    FROM bowler_season
)
SELECT season_key, bowler, wickets, economy, runs_conceded, legal_balls
FROM ranked
WHERE rn = 1
ORDER BY season_key;

-- 2. Most Legal Dot Balls bowled per season (with Dot Ball %)
WITH dots_season AS (
    SELECT
        f.season_key,
        p.player_name AS bowler,
        SUM(f.is_legal_dot_ball) AS legal_dot_balls,
        SUM(f.is_valid_ball) AS legal_balls,
        ROUND(SUM(f.is_legal_dot_ball) * 100.0 / NULLIF(SUM(f.is_valid_ball), 0), 1) AS dot_ball_pct,
        ROUND(SUM(f.bowler_runs_conceded) * 6.0 / NULLIF(SUM(f.is_valid_ball), 0), 2) AS economy,
        ROW_NUMBER() OVER (
            PARTITION BY f.season_key
            ORDER BY SUM(f.is_legal_dot_ball) DESC,
                     SUM(f.bowler_runs_conceded) * 6.0 / NULLIF(SUM(f.is_valid_ball), 0) ASC
        ) AS rn
    FROM fact_deliveries f
    JOIN dim_player p ON f.bowler_key = p.player_key
    GROUP BY f.season_key, p.player_name
)
SELECT season_key, bowler, legal_dot_balls, legal_balls, dot_ball_pct, economy
FROM dots_season
WHERE rn = 1
ORDER BY season_key;

-- 3. All-Time Top 15 Wicket Takers (Bowler-Credited Only)
SELECT
    p.player_name AS bowler,
    COUNT(DISTINCT f.match_id) AS matches_bowled,
    SUM(f.is_bowler_wicket) AS wickets,
    SUM(f.is_valid_ball) AS legal_balls,
    ROUND(SUM(f.bowler_runs_conceded) * 6.0 / NULLIF(SUM(f.is_valid_ball), 0), 2) AS economy,
    ROUND(SUM(f.bowler_runs_conceded) * 1.0 / NULLIF(SUM(f.is_bowler_wicket), 0), 2) AS bowling_avg,
    ROUND(SUM(f.is_valid_ball) * 1.0 / NULLIF(SUM(f.is_bowler_wicket), 0), 2) AS bowling_sr,
    ROUND(SUM(f.is_legal_dot_ball) * 100.0 / NULLIF(SUM(f.is_valid_ball), 0), 1) AS dot_ball_pct
FROM fact_deliveries f
JOIN dim_player p ON f.bowler_key = p.player_key
GROUP BY p.player_name
ORDER BY wickets DESC, economy ASC
LIMIT 15;

-- 4. Phase-wise Scoring & Wicket Profile (Powerplay / Middle / Death)
SELECT
    phase,
    COUNT(*) AS deliveries,
    SUM(is_valid_ball) AS legal_balls,
    SUM(runs_from_ball) AS total_runs,
    ROUND(SUM(runs_from_ball) * 6.0 / NULLIF(SUM(is_valid_ball), 0), 2) AS run_rate,
    SUM(is_wicket) AS wickets,
    SUM(is_four) AS fours,
    SUM(is_six) AS sixes,
    ROUND(SUM(is_legal_dot_ball) * 100.0 / NULLIF(SUM(is_valid_ball), 0), 1) AS dot_ball_pct,
    ROUND((SUM(is_four) + SUM(is_six)) * 100.0 / NULLIF(SUM(is_valid_ball), 0), 1) AS boundary_pct
FROM fact_deliveries
GROUP BY phase
ORDER BY FIELD(phase, 'Powerplay (1-6)', 'Middle (7-15)', 'Death (16-20)');
