-- =============================================================================
-- 05_venues_and_targets.sql
-- Venue Profiles, DLS-Aware Target Extremes & Player of the Match Leaders
-- =============================================================================

USE ipl_analysis;

-- 1. Top 15 Most-Hosted Canonical Venues (with non-DLS 1st-innings avg & chasing %)
SELECT
    v.venue_name,
    v.city,
    v.country,
    v.matches_hosted_total,
    v.matches_with_bbb,
    ROUND(AVG(CASE WHEN m.has_ball_by_ball = 1 AND m.is_dls_effective = 0
                   THEN m.inn1_total_runs END), 1) AS avg_inn1_score_non_dls,
    ROUND(AVG(CASE WHEN m.has_ball_by_ball = 1
                   THEN m.chased_successfully * 100.0 END), 1) AS chasing_win_pct,
    ROUND(AVG(CASE WHEN m.has_ball_by_ball = 1
                   THEN m.total_sixes END), 1) AS avg_sixes_per_match
FROM dim_venue v
LEFT JOIN dim_match m ON v.venue_key = m.venue_key
GROUP BY v.venue_key, v.venue_name, v.city, v.country, v.matches_hosted_total, v.matches_with_bbb
ORDER BY v.matches_hosted_total DESC
LIMIT 15;

-- 2. Highest & Lowest Target Scores per Season (ALL vs NON-DLS!)
SELECT
    season_key,
    MAX(target_score) AS highest_target,
    MIN(target_score) AS lowest_target_all_incl_dls,
    MIN(CASE WHEN is_dls_effective = 0 THEN target_score END) AS lowest_target_non_dls,
    SUM(is_dls_effective) AS dls_matches_count
FROM dim_match
WHERE has_ball_by_ball = 1
GROUP BY season_key
ORDER BY season_key;

-- 3. Top 10 Highest Successful Chases (non-DLS)
SELECT
    season_key,
    match_date,
    venue_name,
    bat_first AS defended_by,
    bat_second AS chased_by,
    target_score,
    inn2_total_runs
FROM dim_match
WHERE has_ball_by_ball = 1
  AND chased_successfully = 1
  AND is_dls_effective = 0
ORDER BY target_score DESC, match_date ASC
LIMIT 10;

-- 4. Top 10 Player of the Match Award Winners (2008-2022 Metadata Scope)
SELECT
    player_of_match AS player_name,
    COUNT(*) AS awards_won
FROM dim_match
WHERE has_metadata = 1
  AND player_of_match IS NOT NULL
GROUP BY player_of_match
ORDER BY awards_won DESC, player_name ASC
LIMIT 10;
