-- =============================================================================
-- 00_database_setup.sql
-- IPL Analytics (2008-2023) | Star Schema DDL & Data Loading (MySQL 8.0)
-- =============================================================================
-- Source CSVs generated reproducibly by: python src/clean_data.py
-- Output directory: data/bi_exports/
-- =============================================================================

CREATE DATABASE IF NOT EXISTS ipl_analysis
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE ipl_analysis;

-- Drop in FK-safe order for clean rebuilds
DROP TABLE IF EXISTS fact_deliveries;
DROP TABLE IF EXISTS dim_match;
DROP TABLE IF EXISTS dim_player;
DROP TABLE IF EXISTS dim_venue;
DROP TABLE IF EXISTS dim_team;
DROP TABLE IF EXISTS dim_season;

-- -----------------------------------------------------------------------------
-- 1. Dimension: Season (16 rows: 2008-2023)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_season (
    season_key             SMALLINT     NOT NULL,
    season_label           VARCHAR(20)  NOT NULL,
    host_country           VARCHAR(40)  NOT NULL,
    num_teams              TINYINT      NOT NULL,
    matches_total          SMALLINT     NOT NULL,
    matches_with_bbb       SMALLINT     NOT NULL,
    matches_metadata_only  SMALLINT     NOT NULL,
    champion               VARCHAR(60)  NULL,
    runner_up              VARCHAR(60)  NULL,
    has_metadata           TINYINT      NOT NULL,
    notes                  VARCHAR(255) NULL,
    PRIMARY KEY (season_key)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 2. Dimension: Team (15 canonical franchises)
--    Rebrands merged: DD->DC, KXIP->PBKS, Supergiants->Supergiant
--    Deccan Chargers kept distinct from Sunrisers Hyderabad (separate entity)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_team (
    team_key      SMALLINT     NOT NULL,
    team_name     VARCHAR(60)  NOT NULL,
    short_code    VARCHAR(10)  NOT NULL,
    status        VARCHAR(15)  NOT NULL,
    history_note  VARCHAR(150) NULL,
    PRIMARY KEY (team_key),
    UNIQUE KEY uq_team_name (team_name)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 3. Dimension: Venue (35 canonical stadiums)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_venue (
    venue_key             SMALLINT      NOT NULL,
    venue_name            VARCHAR(120)  NOT NULL,
    city                  VARCHAR(60)   NOT NULL,
    country               VARCHAR(40)   NOT NULL,
    matches_hosted_total  SMALLINT      NOT NULL,
    matches_with_bbb      SMALLINT      NOT NULL,
    PRIMARY KEY (venue_key),
    UNIQUE KEY uq_venue_name (venue_name)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 4. Dimension: Player (unified batters, non-strikers, bowlers & PoM)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_player (
    player_key              INT         NOT NULL,
    player_name             VARCHAR(80) NOT NULL,
    has_batted              TINYINT     NOT NULL,
    has_bowled              TINYINT     NOT NULL,
    player_of_match_awards  SMALLINT    NOT NULL,
    PRIMARY KEY (player_key),
    UNIQUE KEY uq_player_name (player_name)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 5. Dimension: Match (1,023 unified matches: 1,005 BBB + 18 metadata-only)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_match (
    match_id              INT           NOT NULL,
    match_date            DATE          NOT NULL,
    season_key            SMALLINT      NOT NULL,
    match_number          VARCHAR(40)   NOT NULL,
    match_stage           VARCHAR(30)   NOT NULL,
    is_final              TINYINT       NOT NULL,
    is_playoff            TINYINT       NOT NULL,
    venue_name            VARCHAR(120)  NOT NULL,
    city                  VARCHAR(60)   NOT NULL,
    country               VARCHAR(40)   NOT NULL,
    bat_first             VARCHAR(60)   NOT NULL,
    bat_second            VARCHAR(60)   NOT NULL,
    team1                 VARCHAR(60)   NULL,
    team2                 VARCHAR(60)   NULL,
    toss_winner           VARCHAR(60)   NULL,
    toss_decision         VARCHAR(10)   NULL,
    toss_won_match        TINYINT       NULL,
    winner                VARCHAR(60)   NOT NULL,
    won_by                VARCHAR(20)   NULL,
    margin                DECIMAL(6,1)  NULL,
    chased_successfully   TINYINT       NULL,
    player_of_match       VARCHAR(80)   NULL,
    umpire1               VARCHAR(80)   NULL,
    umpire2               VARCHAR(80)   NULL,
    target_score          SMALLINT      NULL,
    inn1_total_runs       SMALLINT      NULL,
    inn1_wickets          TINYINT       NULL,
    inn1_legal_balls      SMALLINT      NULL,
    inn2_total_runs       SMALLINT      NULL,
    inn2_wickets          TINYINT       NULL,
    inn2_legal_balls      SMALLINT      NULL,
    deliveries_count      SMALLINT      NOT NULL,
    total_match_runs      SMALLINT      NULL,
    total_match_wickets   TINYINT       NULL,
    total_fours           SMALLINT      NULL,
    total_sixes           SMALLINT      NULL,
    has_ball_by_ball      TINYINT       NOT NULL,
    has_metadata          TINYINT       NOT NULL,
    is_dls_meta           TINYINT       NOT NULL,
    is_target_mismatch    TINYINT       NOT NULL,
    is_dls_effective      TINYINT       NOT NULL,
    is_super_over         TINYINT       NOT NULL,
    is_no_result          TINYINT       NOT NULL,
    method                VARCHAR(40)   NULL,
    venue_key             SMALLINT      NOT NULL,
    bat_first_key         SMALLINT      NOT NULL,
    bat_second_key        SMALLINT      NOT NULL,
    winner_key            SMALLINT      NULL, -- NULL for No Result matches
    toss_winner_key       SMALLINT      NULL, -- NULL for 2023 metadata gap
    player_of_match_key   INT           NULL, -- NULL for 2023 metadata gap / NR
    PRIMARY KEY (match_id),
    KEY idx_match_season (season_key),
    KEY idx_match_venue (venue_key),
    KEY idx_match_stage (match_stage),
    CONSTRAINT fk_match_season FOREIGN KEY (season_key) REFERENCES dim_season (season_key),
    CONSTRAINT fk_match_venue  FOREIGN KEY (venue_key)  REFERENCES dim_venue (venue_key),
    CONSTRAINT fk_match_bf     FOREIGN KEY (bat_first_key)  REFERENCES dim_team (team_key),
    CONSTRAINT fk_match_bs     FOREIGN KEY (bat_second_key) REFERENCES dim_team (team_key)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 6. Fact: Deliveries (239,693 ball-by-ball rows, grain = 1 delivery)
-- -----------------------------------------------------------------------------
CREATE TABLE fact_deliveries (
    delivery_id            INT          NOT NULL,
    match_id               INT          NOT NULL,
    season_key             SMALLINT     NOT NULL,
    venue_key              SMALLINT     NOT NULL,
    delivery_seq           SMALLINT     NOT NULL,
    innings                TINYINT      NOT NULL,
    over_num               TINYINT      NOT NULL,
    ball_num               TINYINT      NOT NULL,
    phase                  VARCHAR(20)  NOT NULL,
    batting_team_key       SMALLINT     NOT NULL,
    bowling_team_key       SMALLINT     NOT NULL,
    batter_key             INT          NOT NULL,
    non_striker_key        INT          NOT NULL,
    bowler_key             INT          NOT NULL,
    batter_runs            TINYINT      NOT NULL,
    extra_runs             TINYINT      NOT NULL,
    runs_from_ball         TINYINT      NOT NULL,
    bowler_runs_conceded   TINYINT      NOT NULL,
    extra_type             VARCHAR(30)  NOT NULL,
    is_valid_ball          TINYINT      NOT NULL,
    is_ball_rebowled       TINYINT      NOT NULL,
    is_wide                TINYINT      NOT NULL,
    is_no_ball             TINYINT      NOT NULL,
    is_batter_ball_faced   TINYINT      NOT NULL,
    is_four                TINYINT      NOT NULL,
    is_six                 TINYINT      NOT NULL,
    is_dot_ball            TINYINT      NOT NULL,
    is_legal_dot_ball      TINYINT      NOT NULL,
    is_wicket              TINYINT      NOT NULL,
    dismissal_method       VARCHAR(30)  NOT NULL,
    player_out_key         INT          NULL,
    is_bowler_wicket       TINYINT      NOT NULL,
    is_non_bowler_wicket   TINYINT      NOT NULL,
    innings_runs_after     SMALLINT     NOT NULL,
    innings_wickets_after  TINYINT      NOT NULL,
    batter_cum_runs        SMALLINT     NOT NULL,
    batter_cum_balls_faced SMALLINT     NOT NULL,
    target_score           SMALLINT     NOT NULL,
    is_dls_effective       TINYINT      NOT NULL,
    PRIMARY KEY (delivery_id),
    KEY idx_fact_match (match_id),
    KEY idx_fact_season_batter (season_key, batter_key),
    KEY idx_fact_season_bowler (season_key, bowler_key),
    KEY idx_fact_phase (phase),
    CONSTRAINT fk_fact_match   FOREIGN KEY (match_id)         REFERENCES dim_match (match_id),
    CONSTRAINT fk_fact_season  FOREIGN KEY (season_key)       REFERENCES dim_season (season_key),
    CONSTRAINT fk_fact_venue   FOREIGN KEY (venue_key)        REFERENCES dim_venue (venue_key),
    CONSTRAINT fk_fact_batteam FOREIGN KEY (batting_team_key) REFERENCES dim_team (team_key),
    CONSTRAINT fk_fact_bwlteam FOREIGN KEY (bowling_team_key) REFERENCES dim_team (team_key),
    CONSTRAINT fk_fact_batter  FOREIGN KEY (batter_key)       REFERENCES dim_player (player_key),
    CONSTRAINT fk_fact_bowler  FOREIGN KEY (bowler_key)       REFERENCES dim_player (player_key)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Optional: Load CSVs via MySQL client with --local-infile=1
-- Update paths if running from a different directory.
-- -----------------------------------------------------------------------------
/*
SET GLOBAL local_infile = 1;

LOAD DATA LOCAL INFILE '<PROJECT_PATH>/data/bi_exports/dim_season.csv'
INTO TABLE dim_season
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '<PROJECT_PATH>/data/bi_exports/dim_team.csv'
INTO TABLE dim_team
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '<PROJECT_PATH>/data/bi_exports/dim_venue.csv'
INTO TABLE dim_venue
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '<PROJECT_PATH>/data/bi_exports/dim_player.csv'
INTO TABLE dim_player
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '<PROJECT_PATH>/data/bi_exports/dim_match.csv'
INTO TABLE dim_match
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 ROWS
(match_id, match_date, season_key, match_number, match_stage, is_final, is_playoff,
 venue_name, city, country, bat_first, bat_second,
 @team1, @team2, @toss_winner, @toss_decision, @toss_won_match,
 winner, @won_by, @margin, @chased_successfully, @player_of_match, @umpire1, @umpire2,
 @target_score, @inn1_total_runs, @inn1_wickets, @inn1_legal_balls,
 @inn2_total_runs, @inn2_wickets, @inn2_legal_balls,
 deliveries_count, @total_match_runs, @total_match_wickets, @total_fours, @total_sixes,
 has_ball_by_ball, has_metadata, is_dls_meta, is_target_mismatch, is_dls_effective,
 is_super_over, is_no_result, @method,
 venue_key, bat_first_key, bat_second_key, @winner_key, @toss_winner_key, @player_of_match_key)
SET
 team1 = NULLIF(@team1, ''), team2 = NULLIF(@team2, ''),
 toss_winner = NULLIF(@toss_winner, ''), toss_decision = NULLIF(@toss_decision, ''),
 toss_won_match = NULLIF(@toss_won_match, ''), won_by = NULLIF(@won_by, ''),
 margin = NULLIF(@margin, ''), chased_successfully = NULLIF(@chased_successfully, ''),
 player_of_match = NULLIF(@player_of_match, ''), umpire1 = NULLIF(@umpire1, ''), umpire2 = NULLIF(@umpire2, ''),
 target_score = NULLIF(@target_score, ''),
 inn1_total_runs = NULLIF(@inn1_total_runs, ''), inn1_wickets = NULLIF(@inn1_wickets, ''), inn1_legal_balls = NULLIF(@inn1_legal_balls, ''),
 inn2_total_runs = NULLIF(@inn2_total_runs, ''), inn2_wickets = NULLIF(@inn2_wickets, ''), inn2_legal_balls = NULLIF(@inn2_legal_balls, ''),
 total_match_runs = NULLIF(@total_match_runs, ''), total_match_wickets = NULLIF(@total_match_wickets, ''),
 total_fours = NULLIF(@total_fours, ''), total_sixes = NULLIF(@total_sixes, ''),
 method = NULLIF(@method, ''),
 winner_key = NULLIF(@winner_key, ''), toss_winner_key = NULLIF(@toss_winner_key, ''),
 player_of_match_key = NULLIF(@player_of_match_key, '');

LOAD DATA LOCAL INFILE '<PROJECT_PATH>/data/bi_exports/fact_deliveries.csv'
INTO TABLE fact_deliveries
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 ROWS
(delivery_id, match_id, season_key, venue_key, delivery_seq, innings, over_num, ball_num, phase,
 batting_team_key, bowling_team_key, batter_key, non_striker_key, bowler_key,
 batter_runs, extra_runs, runs_from_ball, bowler_runs_conceded, extra_type,
 is_valid_ball, is_ball_rebowled, is_wide, is_no_ball, is_batter_ball_faced,
 is_four, is_six, is_dot_ball, is_legal_dot_ball, is_wicket, dismissal_method,
 @player_out_key, is_bowler_wicket, is_non_bowler_wicket,
 innings_runs_after, innings_wickets_after, batter_cum_runs, batter_cum_balls_faced,
 target_score, is_dls_effective)
SET player_out_key = NULLIF(@player_out_key, '');
*/
