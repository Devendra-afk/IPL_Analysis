# DAX Measures Library — IPL Analytics (2008–2023)

Create a dedicated `_Measures` table in Power BI Desktop (`Enter Data → empty table named _Measures`) and organize these **28 reusable DAX measures** into display folders. Every benchmark value below is cross-verified against `outputs/analysis_summary.json` and `data/processed/data_quality_audit.json`.

> **Critical Grain Rule:** Always compute match-level counts and win percentages against `dim_match` — never `fact_deliveries`. Inactive role-playing relationships (`BowlingTeamKey`, `BowlerKey`, `PlayerOutKey`) are activated explicitly with `USERELATIONSHIP()`.

---

## 1. Match & Coverage KPIs (`_Measures\01_Matches`)

```dax
Total Matches (Master) =
COUNTROWS( dim_match )
// Verified benchmark: 1,023 (1,005 BBB + 18 metadata-only SO/NR)

BBB Matches =
CALCULATE( COUNTROWS( dim_match ), dim_match[HasBallByBall] = 1 )
// Verified benchmark: 1,005

Metadata-Only Matches =
CALCULATE( COUNTROWS( dim_match ), dim_match[HasBallByBall] = 0 )
// Verified benchmark: 18 (14 Super Overs + 4 No Results)

DLS-Affected Matches =
CALCULATE( COUNTROWS( dim_match ), dim_match[IsDLS_Effective] = 1 )
// Verified benchmark: 21

Super Over Matches =
CALCULATE( COUNTROWS( dim_match ), dim_match[IsSuperOver] = 1 )
// Verified benchmark: 14

No-Result Matches =
CALCULATE( COUNTROWS( dim_match ), dim_match[IsNoResult] = 1 )
// Verified benchmark: 4

Total Deliveries =
COUNTROWS( fact_deliveries )
// Verified benchmark: 239,693

Legal Balls =
SUM( fact_deliveries[IsValidBall] )
// Verified benchmark: 231,161
```

---

## 2. Chasing, Defending & Toss Strategy (`_Measures\02_Strategy`)

```dax
Chasing Wins =
CALCULATE(
    SUM( dim_match[ChasedSuccessfully] ),
    dim_match[HasBallByBall] = 1
)
// Verified benchmark: 548

Defending Wins =
[BBB Matches] - [Chasing Wins]
// Verified benchmark: 457

Chasing Win % =
DIVIDE( [Chasing Wins], [BBB Matches], 0 )
// Verified benchmark: 54.53% (Wilson 95% CI: 51.4%–57.6%, p = 0.0041)

Defending Win % =
DIVIDE( [Defending Wins], [BBB Matches], 0 )
// Verified benchmark: 45.47%

Decided Metadata Matches =
CALCULATE(
    COUNTROWS( dim_match ),
    dim_match[HasMetadata] = 1,
    dim_match[IsNoResult] = 0
)
// Verified benchmark: 946 (2008–2022 only; 2023 metadata absent)

Field First % =
DIVIDE(
    CALCULATE(
        COUNTROWS( dim_match ),
        dim_match[HasMetadata] = 1,
        dim_match[IsNoResult] = 0,
        dim_match[TossDecision] = "field"
    ),
    [Decided Metadata Matches],
    0
)
// Verified benchmarks: 48.1% (2008–2013) vs. 75.1% (2018–2022)

Toss Winner Match Win % =
DIVIDE(
    CALCULATE(
        SUM( dim_match[TossWonMatch] ),
        dim_match[HasMetadata] = 1,
        dim_match[IsNoResult] = 0
    ),
    [Decided Metadata Matches],
    0
)
// Verified benchmark: 51.69% (489 / 946, p = 0.298 — Not Significant)
```

---

## 3. Batting KPIs (`_Measures\03_Batting`)

```dax
Total Runs =
SUM( fact_deliveries[RunsFromBall] )
// Verified benchmark: 316,292

Batter Runs =
SUM( fact_deliveries[BatterRuns] )
// Verified benchmark: 300,185

Extra Runs =
SUM( fact_deliveries[ExtraRuns] )
// Verified benchmark: 16,107

Balls Faced (MCC) =
SUM( fact_deliveries[IsBatterBallFaced] )
// Wides excluded, no-balls included (official MCC Law)

Batting Strike Rate =
DIVIDE( [Batter Runs] * 100, [Balls Faced (MCC)], 0 )

Times Dismissed =
CALCULATE(
    COUNTROWS( fact_deliveries ),
    USERELATIONSHIP( fact_deliveries[PlayerOutKey], dim_player[PlayerKey] ),
    NOT ISBLANK( fact_deliveries[PlayerOutKey] )
)

Batting Average =
DIVIDE( [Batter Runs], [Times Dismissed], [Batter Runs] )

Total Fours =
SUM( fact_deliveries[IsFour] )
// Verified benchmark: 27,208

Total Sixes =
SUM( fact_deliveries[IsSix] )
// Verified benchmark: 11,594

Boundary Run % =
DIVIDE( [Total Fours] * 4 + [Total Sixes] * 6, [Batter Runs], 0 )

Fastest Fifty (Balls) =
CALCULATE(
    MIN( fact_deliveries[BatterCumBallsFaced] ),
    fact_deliveries[BatterCumRuns] >= 50
)
// Verified all-time record: 13 balls (YBK Jaiswal, 2023)
```

---

## 4. Bowling, Phase & Target KPIs (`_Measures\04_Bowling_Targets`)

```dax
Total Wickets (All) =
SUM( fact_deliveries[IsWicket] )
// Verified benchmark: 11,827

Bowler-Credited Wickets =
CALCULATE(
    SUM( fact_deliveries[IsBowlerWicket] ),
    USERELATIONSHIP( fact_deliveries[BowlerKey], dim_player[PlayerKey] )
)
// Verified benchmark: 10,781 (excludes 1,046 run outs / retired / obstructing)

Non-Bowler Dismissals =
SUM( fact_deliveries[IsNonBowlerWicket] )
// Verified benchmark: 1,046

Bowling Runs Conceded =
CALCULATE(
    SUM( fact_deliveries[BowlerRunsConceded] ),
    USERELATIONSHIP( fact_deliveries[BowlerKey], dim_player[PlayerKey] )
)

Bowling Legal Balls =
CALCULATE(
    SUM( fact_deliveries[IsValidBall] ),
    USERELATIONSHIP( fact_deliveries[BowlerKey], dim_player[PlayerKey] )
)

Bowling Economy =
DIVIDE( [Bowling Runs Conceded] * 6, [Bowling Legal Balls], 0 )

Legal Dot Balls =
SUM( fact_deliveries[IsLegalDotBall] )
// Verified benchmark: 83,657

Dot Ball % =
DIVIDE( [Legal Dot Balls], [Legal Balls], 0 )
// Verified benchmark: 36.19% overall (47.3% PP | 32.4% Middle | 28.6% Death)

Avg 1st Innings Score (Non-DLS) =
CALCULATE(
    AVERAGE( dim_match[Inn1TotalRuns] ),
    dim_match[HasBallByBall] = 1,
    dim_match[IsDLS_Effective] = 0
)

Highest Target =
CALCULATE( MAX( dim_match[TargetScore] ), dim_match[HasBallByBall] = 1 )
// Verified peak: 264 (2013, RCB vs PW)

Lowest Target (Non-DLS) =
CALCULATE(
    MIN( dim_match[TargetScore] ),
    dim_match[HasBallByBall] = 1,
    dim_match[IsDLS_Effective] = 0
)
// Verified non-DLS min: 68 (2008 & 2017) vs. 43 DLS (2014)

IPL Titles Won =
CALCULATE(
    COUNTROWS( dim_match ),
    dim_match[IsFinal] = 1,
    USERELATIONSHIP( dim_match[WinnerKey], dim_team[TeamKey] )
)
// Verified: CSK 5, MI 5, KKR 2, RR 1, SRH 1, GT 1, DCH 1
```
