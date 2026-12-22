-- =============================================================================
-- 02_season_awards_and_batting.sql
-- Orange Cap, Most Sixes, Fastest Fifty (MCC-Compliant) & All-Time Batters
-- =============================================================================

USE ipl_analysis;

-- 1. Orange Cap winner per season (with Strike Rate, Average, 4s & 6s)
WITH batter_season AS (
    SELECT
        f.season_key,
        p.player_name AS batter,
        SUM(f.batter_runs) AS total_runs,
        SUM(f.is_batter_ball_faced) AS balls_faced,
        SUM(f.is_four) AS fours,
        SUM(f.is_six) AS sixes,
        COUNT(DISTINCT f.match_id) AS innings_batted
    FROM fact_deliveries f
    JOIN dim_player p ON f.batter_key = p.player_key
    GROUP BY f.season_key, p.player_name
),
dismissals AS (
    SELECT
        f.season_key,
        p.player_name AS batter,
        COUNT(*) AS times_out
    FROM fact_deliveries f
    JOIN dim_player p ON f.player_out_key = p.player_key
    WHERE f.player_out_key IS NOT NULL
    GROUP BY f.season_key, p.player_name
),
ranked AS (
    SELECT
        b.season_key,
        b.batter,
        b.total_runs,
        b.balls_faced,
        COALESCE(d.times_out, 0) AS times_out,
        ROUND(b.total_runs * 100.0 / NULLIF(b.balls_faced, 0), 2) AS strike_rate,
        ROUND(b.total_runs / NULLIF(d.times_out, 0), 2) AS batting_avg,
        b.fours,
        b.sixes,
        RANK() OVER (PARTITION BY b.season_key ORDER BY b.total_runs DESC) AS rnk
    FROM batter_season b
    LEFT JOIN dismissals d
        ON b.season_key = d.season_key AND b.batter = d.batter
)
SELECT
    season_key, batter, total_runs, balls_faced, strike_rate, batting_avg, fours, sixes
FROM ranked
WHERE rnk = 1
ORDER BY season_key;

-- 2. Most Sixes per season (ties broken by higher total season runs)
WITH sixes_season AS (
    SELECT
        f.season_key,
        p.player_name AS batter,
        SUM(f.is_six) AS sixes,
        SUM(f.batter_runs) AS total_runs,
        ROW_NUMBER() OVER (
            PARTITION BY f.season_key
            ORDER BY SUM(f.is_six) DESC, SUM(f.batter_runs) DESC
        ) AS rn
    FROM fact_deliveries f
    JOIN dim_player p ON f.batter_key = p.player_key
    GROUP BY f.season_key, p.player_name
)
SELECT season_key, batter, sixes, total_runs
FROM sixes_season
WHERE rn = 1
ORDER BY season_key;

-- 3. Fastest Fifty per season (MCC Law: wides excluded, no-balls included)
WITH fifty_reached AS (
    SELECT
        f.season_key,
        f.match_id,
        p.player_name AS batter,
        t.short_code AS team,
        f.batter_cum_balls_faced AS balls_for_fifty,
        f.batter_cum_runs AS runs_on_milestone_ball,
        ROW_NUMBER() OVER (
            PARTITION BY f.season_key
            ORDER BY f.batter_cum_balls_faced ASC, f.batter_cum_runs DESC, f.match_id ASC
        ) AS rn
    FROM fact_deliveries f
    JOIN dim_player p ON f.batter_key = p.player_key
    JOIN dim_team t   ON f.batting_team_key = t.team_key
    WHERE f.batter_cum_runs >= 50
)
SELECT season_key, match_id, batter, team, balls_for_fifty, runs_on_milestone_ball
FROM fifty_reached
WHERE rn = 1
ORDER BY season_key;

-- 4. All-Time Top 15 Run Scorers (with MCC Strike Rate & Boundary % of Runs)
SELECT
    p.player_name AS batter,
    COUNT(DISTINCT f.match_id) AS innings,
    SUM(f.batter_runs) AS total_runs,
    SUM(f.is_batter_ball_faced) AS balls_faced,
    ROUND(SUM(f.batter_runs) * 100.0 / NULLIF(SUM(f.is_batter_ball_faced), 0), 2) AS strike_rate,
    SUM(f.is_four) AS fours,
    SUM(f.is_six) AS sixes,
    ROUND((SUM(f.is_four) * 4 + SUM(f.is_six) * 6) * 100.0 / NULLIF(SUM(f.batter_runs), 0), 1) AS boundary_run_pct
FROM fact_deliveries f
JOIN dim_player p ON f.batter_key = p.player_key
GROUP BY p.player_name
ORDER BY total_runs DESC
LIMIT 15;
