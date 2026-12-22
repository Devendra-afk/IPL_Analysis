-- =============================================================================
-- 04_team_titles_and_chasing.sql
-- IPL Titles, Finals, Match-Grain Chasing Win % & Toss Impact (2008-2022)
-- =============================================================================

USE ipl_analysis;

-- 1. IPL Championships & Final Appearances by Franchise (2008-2023)
WITH finals AS (
    SELECT
        season_key,
        winner AS champion,
        CASE WHEN winner = bat_first THEN bat_second ELSE bat_first END AS runner_up
    FROM dim_match
    WHERE is_final = 1
),
appearances AS (
    SELECT champion AS team, 1 AS is_win, 0 AS is_loss FROM finals
    UNION ALL
    SELECT runner_up AS team, 0 AS is_win, 1 AS is_loss FROM finals
)
SELECT
    team,
    SUM(is_win) AS titles_won,
    SUM(is_loss) AS runners_up,
    COUNT(*) AS finals_played,
    ROUND(SUM(is_win) * 100.0 / COUNT(*), 1) AS final_win_pct
FROM appearances
GROUP BY team
ORDER BY titles_won DESC, finals_played DESC, team ASC;

-- 2. Chasing vs. Defending Win % by Season (CORRECT match grain!)
SELECT
    season_key,
    COUNT(*) AS decided_matches,
    SUM(chased_successfully) AS chasing_wins,
    COUNT(*) - SUM(chased_successfully) AS defending_wins,
    ROUND(SUM(chased_successfully) * 100.0 / COUNT(*), 1) AS chasing_win_pct,
    ROUND((COUNT(*) - SUM(chased_successfully)) * 100.0 / COUNT(*), 1) AS defending_win_pct
FROM dim_match
WHERE has_ball_by_ball = 1
GROUP BY season_key
ORDER BY season_key;

-- 3. Team Win % While Chasing (2008-2023, Active vs Defunct)
SELECT
    m.bat_second AS team,
    t.status,
    COUNT(*) AS matches_chased,
    SUM(m.chased_successfully) AS chases_won,
    ROUND(SUM(m.chased_successfully) * 100.0 / COUNT(*), 2) AS chasing_win_pct
FROM dim_match m
JOIN dim_team t ON m.bat_second_key = t.team_key
WHERE m.has_ball_by_ball = 1
GROUP BY m.bat_second, t.status
ORDER BY chasing_win_pct DESC;

-- 4. Toss Decision Trend & Toss-Winner Match Win % (2008-2022 Metadata Scope)
SELECT
    season_key,
    COUNT(*) AS decided_matches,
    SUM(CASE WHEN toss_decision = 'field' THEN 1 ELSE 0 END) AS chose_field,
    ROUND(SUM(CASE WHEN toss_decision = 'field' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS field_first_pct,
    SUM(toss_won_match) AS toss_winner_won_match,
    ROUND(SUM(toss_won_match) * 100.0 / COUNT(*), 1) AS toss_win_match_pct
FROM dim_match
WHERE has_metadata = 1
  AND is_no_result = 0
GROUP BY season_key
ORDER BY season_key;

-- 5. Complete IPL Finals Ledger (2008-2023)
SELECT
    season_key,
    match_date,
    venue_name,
    bat_first,
    bat_second,
    inn1_total_runs,
    target_score,
    winner AS champion,
    is_dls_effective,
    player_of_match
FROM dim_match
WHERE is_final = 1
ORDER BY season_key;
