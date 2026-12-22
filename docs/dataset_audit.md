# Empirical Data Quality Audit & Tutorial Bug Log

Generated directly from `data/processed/data_quality_audit.json` via `python src/clean_data.py`.

## 1. Raw Source Profiling
| Metric | `ball_by_ball_ipl.csv` | `ipl-matches.csv` |
|---|---|---|
| Rows | `239,693` | `950` |
| Columns | `34` (+ unnamed index) | `20` |
| Unique Matches | `1,005` | `950` |
| Date Range | `2008-04-18` to `2023-05-29` | `2008-04-18` to `2022-05-29` |
| Raw Unique Venues | `41` | `49` |
| Raw Unique Teams | `18` | `18` |
| Exact Duplicate Rows | `0` | `0` |
| `Batter + Extra ≠ Runs From Ball` | `0` rows | — |
| Player Name Casing/Space Duplicates | `0` | — |

**Expected Structural Nulls (`ball_by_ball_ipl.csv`):**
- `Method`, `Player Out`, `Player Out Runs`, `Player Out Balls Faced`: `227,866` nulls each (= exact non-wicket deliveries: `239,693 - 11,827 = 227,866`).
- `Runs to Get`: `123,927` nulls (= Innings 1 deliveries where no target is being chased yet).

## 2. Source-Level Anomalies Identified
1. **Duplicate `(Match ID, Innings, Over, Ball, Ball Rebowled)` Keys (`470` rows):** Caused by consecutive wides/no-balls on the same nominal ball number (e.g., Match `335982`, Inn 2, Over 7.4). Handled safely via monotonic `DeliverySeq` + surrogate `DeliveryID`.
2. **21 DLS / Rain-Revised Targets:** Exactly **21 matches** have `Target Score ≠ Innings 1 Total Runs + 1` (including the **2023 Final, `1370353`**, where GT posted 214/4 and CSK chased a DLS-revised 171 in 15 overs, plus `1359476` in 2023). Match IDs: `336022, 336025, 392183, 392186, 392214, 501215, 501245, 501255, 733993, 829743, 829807, 980943, 980989, 980997, 980999, 1082648, 1136566, 1136578, 1136592, 1359476, 1370353`.
3. **1 Negative `Balls Remaining` Row:** Match `419155` (`2010-04-15`, Innings 1, Over `20.7`, `Balls Remaining = -1`), a harmless tracking artifact from rebowled deliveries in the 20th over.
4. **Negative `Runs to Get` (`375` rows):** Normal in chasing wins where the winning boundary/six pushes `Innings Runs` past `Target Score`.
5. **18 Metadata-Only Matches (`2008–2022`):** **14 Super Over ties** and **4 No-Result/abandoned matches** exist in `ipl-matches.csv` with zero rows in `ball_by_ball_ipl.csv`. Preserved in `dim_match` with `HasBallByBall = 0`.
6. **Missing 2023 Match Metadata & 1 Missing Match:** `ipl-matches.csv` ends at the 2022 Final, leaving 73 IPL 2023 matches without toss, umpire, or Player of the Match metadata. Match `1359519` (LSG vs CSK, `2023-05-03`, rain-abandoned) is absent from both files.

## 3. Tutorial & Raw-Column Bugs Quantified and Fixed

| # | Bug | Root Cause | Empirical Impact | Fix Applied |
|---|---|---|---|---|
| 1 | **Delivery-Grain Chasing Win %** | `EDA.ipynb` Cell 69 grouped `df` (deliveries) instead of unique matches | **Wrong: `53.38%`** vs **Correct: `54.53%`** (**`-1.15 pp` bias** because shorter chases have fewer rows) | Computed strictly on `dim_match` (`HasBallByBall = 1`) |
| 2 | **Raw `Batter Balls Faced` Bug** | Raw CSV incorrectly incremented on wides and failed to increment on no-balls (and reset on dismissals) | **`55,692` rows** disagree with MCC Laws! Altered 2009 Gilchrist (`16→17`), 2011 Valthaty (`24→23`), 2013 Gayle (`16→17`), 2022 Cummins (`13→14`) | Recomputed `IsBatterBallFaced = (IsWide == 0)` and cumulative `BatterCumBallsFaced` |
| 3 | **`.str.title()` Player Mangling** | Tutorial applied `.str.title()` despite `0` raw casing duplicates | **`390` batter names** mangled (e.g., `AB de Villiers → Ab De Villiers`, `AB McDonald → Ab Mcdonald`) | Applied `.str.strip()` only; preserved authentic casing |
| 4 | **Missed Venue Renames** | Tutorial omitted period in `"Dr. Y.S. Rajasekhara Reddy..."` and missed `"Subrata Roy Sahara → MCA Pune"` | Split Pune matches across two names (`16 + 35 = 51`) | Unified **35 canonical venues** across both raw CSVs (`41` + `49` raw labels → `35` stadiums) |
| 5 | **Missed Franchise Rename** | Tutorial omitted `"Rising Pune Supergiants → Rising Pune Supergiant"` | Split 2016/2017 franchise records | Merged `DD→DC`, `KXIP→PBKS`, `Supergiants→Supergiant`; kept `DCH` (2008–2012) distinct from `SRH` (2013–2023) |
| 6 | **Non-Bowler Dismissals** | Separating 6 bowler-credited dismissals from run outs / retired / obstructing | **`1,046` non-bowler dismissals** out of `11,827` total (`8.8%`) | Explicit `IsBowlerWicket` (`10,781`) vs `IsNonBowlerWicket` (`1,046`) flags |
| 7 | **Unflagged DLS Targets** | Naive `MIN(Target Score)` mixes 5–10 over rain-affected targets with full 20-over matches | e.g. 2014 min appears as **`43` (DLS)** instead of **`71` (non-DLS)**; 2017 **`48` vs `68`** | Added `IsDLS_Effective` flag & dual plotting |

## 4. Automated Post-Clean Reconciliation (All 7 Checks Passed)
- `runs_sum_matches_raw`: **`TRUE`** (`316,292` runs)
- `batter_plus_extra_equals_total`: **`TRUE`** (`300,185 + 16,107 = 316,292`)
- `bowler_plus_non_bowler_equals_total_wickets`: **`TRUE`** (`10,781 + 1,046 = 11,827`)
- `no_orphan_match_keys`: **`TRUE`**
- `no_orphan_venue_keys`: **`TRUE`**
- `no_orphan_team_keys`: **`TRUE`**
- `no_orphan_player_keys`: **`TRUE`**
