# Star Schema Design & Data Dictionary

## 1. Architecture Overview
The BI and SQL layers use a clean **star schema** centered on `fact_deliveries` (grain: **1 bowled delivery**), surrounded by five conformed dimension tables including `dim_match` (grain: **1 scheduled/completed match**).

```mermaid
erDiagram
    DIM_SEASON ||--o{ DIM_MATCH : "has matches"
    DIM_SEASON ||--o{ FACT_DELIVERIES : "season"
    DIM_VENUE  ||--o{ DIM_MATCH : "hosts"
    DIM_VENUE  ||--o{ FACT_DELIVERIES : "venue"
    DIM_TEAM   ||--o{ DIM_MATCH : "bat_first / bat_second / winner"
    DIM_TEAM   ||--o{ FACT_DELIVERIES : "batting / bowling team"
    DIM_PLAYER ||--o{ FACT_DELIVERIES : "batter / bowler / non_striker / player_out"
    DIM_MATCH  ||--o{ FACT_DELIVERIES : "contains deliveries"

    DIM_SEASON {
        smallint season_key PK
        varchar season_label
        varchar host_country
        tinyint num_teams
        varchar champion
        varchar runner_up
        tinyint has_metadata
    }
    DIM_TEAM {
        smallint team_key PK
        varchar team_name UK
        varchar short_code
        varchar status
        varchar history_note
    }
    DIM_VENUE {
        smallint venue_key PK
        varchar venue_name UK
        varchar city
        varchar country
        smallint matches_hosted_total
    }
    DIM_PLAYER {
        int player_key PK
        varchar player_name UK
        tinyint has_batted
        tinyint has_bowled
        smallint player_of_match_awards
    }
    DIM_MATCH {
        int match_id PK
        date match_date
        smallint season_key FK
        varchar match_stage
        tinyint is_final
        tinyint has_ball_by_ball
        tinyint has_metadata
        tinyint is_dls_effective
        tinyint is_super_over
        tinyint is_no_result
        tinyint chased_successfully
        tinyint toss_won_match
        smallint target_score
    }
    FACT_DELIVERIES {
        int delivery_id PK
        int match_id FK
        smallint season_key FK
        smallint venue_key FK
        smallint batting_team_key FK
        smallint bowling_team_key FK
        int batter_key FK
        int bowler_key FK
        tinyint innings
        tinyint over_num
        varchar phase
        tinyint batter_runs
        tinyint runs_from_ball
        tinyint is_batter_ball_faced
        tinyint is_valid_ball
        tinyint is_legal_dot_ball
        tinyint is_bowler_wicket
        smallint batter_cum_runs
        smallint batter_cum_balls_faced
    }
```

> **Note on Power BI Role-Playing Keys:** `dim_team` and `dim_player` connect to multiple keys on `fact_deliveries` and `dim_match`. In Power BI Desktop, mark the primary relationship (`BattingTeamKey`, `BatterKey`) as **Active** and secondary relationships (`BowlingTeamKey`, `BowlerKey`, `PlayerOutKey`, `WinnerKey`, `TossWinnerKey`) as **Inactive**, activating them explicitly with `USERELATIONSHIP()` in DAX (detailed in [`powerbi/DAX_Measures.md`](../powerbi/DAX_Measures.md)).

## 2. Grain Definitions & Critical Rules
| Table | Grain | Key Analytical Rule |
|---|---|---|
| `fact_deliveries` | 1 physical delivery bowled (incl. wides & no-balls) | Never average match-level columns (`ChasedSuccessfully`, `TargetScore`) directly on this table! |
| `dim_match` | 1 match (1,005 BBB + 18 metadata-only = 1,023) | Use `has_ball_by_ball = 1` for delivery-derived KPIs; use `has_metadata = 1 AND is_no_result = 0` for toss & PoM KPIs |
| `dim_season` | 1 IPL edition (2008–2023) | Calendar year key aligns `2007/08 → 2008`, `2009/10 → 2010`, `2020/21 → 2020` |
| `dim_team` | 1 canonical franchise | Merges `DD → DC`, `KXIP → PBKS`, `Supergiants → Supergiant`; keeps `DCH` and `SRH` separate |
| `dim_venue` | 1 canonical physical stadium | Strips `, City` suffixes and merges historical renames (Kotla/Kotla, Motera/Narendra Modi, Subrata Roy Sahara/MCA Pune) |
| `dim_player` | 1 unique player name (authentic casing) | Union of batters, non-strikers, bowlers, and PoM winners |

## 3. Key Engineered Columns (`fact_deliveries`)
- `IsBatterBallFaced`: `1` if delivery is NOT a wide (official MCC Law: wides excluded, no-balls included).
- `BatterCumBallsFaced`: Recomputed cumulative `IsBatterBallFaced` per `(MatchID, Innings, Batter)` — replaces the buggy raw CSV column.
- `IsBowlerWicket`: `1` only for `caught`, `bowled`, `lbw`, `caught and bowled`, `stumped`, `hit wicket`.
- `IsNonBowlerWicket`: `1` for `run out`, `retired hurt`, `retired out`, `obstructing the field`.
- `IsLegalDotBall`: `1` when `IsValidBall = 1 AND RunsFromBall = 0`.
- `Phase`: `Powerplay (1-6)`, `Middle (7-15)`, `Death (16-20)`.
- `IsDLS_Effective`: `1` if `method = 'D/L'` in metadata OR `TargetScore ≠ Inn1TotalRuns + 1` (catches 2023 Final and rain-revised games).
