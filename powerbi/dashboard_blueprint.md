# Power BI Dashboard Blueprint (4-Page Executive Report)

Build this interactive report in **Microsoft Power BI Desktop** using the pre-cleaned star-schema CSVs in `data/bi_exports/` and the 28 DAX measures in [`DAX_Measures.md`](DAX_Measures.md).

## 1. Data Model & Relationships
Load all 6 CSV files via **Get Data → Text/CSV** (`UTF-8`, auto-detect headers, verify integer/date types in Power Query):

| From Table (Many) | Column | To Table (One) | Column | Cardinality | Active? |
|---|---|---|---|---|---|
| `fact_deliveries` | `MatchID` | `dim_match` | `MatchID` | `*:1` | **Yes** |
| `fact_deliveries` | `SeasonKey` | `dim_season` | `SeasonKey` | `*:1` | **Yes** |
| `fact_deliveries` | `VenueKey` | `dim_venue` | `VenueKey` | `*:1` | **Yes** |
| `fact_deliveries` | `BattingTeamKey` | `dim_team` | `TeamKey` | `*:1` | **Yes** |
| `fact_deliveries` | `BowlingTeamKey` | `dim_team` | `TeamKey` | `*:1` | No (`USERELATIONSHIP`) |
| `fact_deliveries` | `BatterKey` | `dim_player` | `PlayerKey` | `*:1` | **Yes** |
| `fact_deliveries` | `BowlerKey` | `dim_player` | `PlayerKey` | `*:1` | No (`USERELATIONSHIP`) |
| `fact_deliveries` | `PlayerOutKey` | `dim_player` | `PlayerKey` | `*:1` | No (`USERELATIONSHIP`) |
| `dim_match` | `SeasonKey` | `dim_season` | `SeasonKey` | `*:1` | No (avoid ambiguity) |
| `dim_match` | `VenueKey` | `dim_venue` | `VenueKey` | `*:1` | No (avoid ambiguity) |

> **Best Practice:** Keep single-direction (`One → Many`) cross-filtering everywhere. Hide all surrogate `*Key` columns from Report View.

## 2. Theme & Visual Standards
- **Canvas:** 16:9 (`1280 × 720 px`), light slate background `#F8FAFC`, white rounded visual cards (`8 px` radius, subtle `#E2E8F0` border).
- **Palette:** Navy `#0F172A` (headers/titles), Royal Blue `#2563EB` (chasing / primary), Amber `#F59E0B` (titles / highlights), Orange `#F97316` (batting), Purple `#7C3AED` (bowling), Teal `#0D9488` (venues/dots).
- **Global Top Header Slicers (synced across pages):** `Season` (dropdown), `Team` (`dim_team[TeamName]`), `Match Stage` (`League / Playoffs / Final`), `DLS Filter` (`All / Exclude DLS`).

## 3. Page-by-Page Layout

### Page 1 — Executive Overview & Championships
- **KPI Strip (5 cards):** Total Matches (`1,023`), BBB Matches (`1,005`), Total Runs, Total Sixes, Chasing Win % (`Match Grain`).
- **Main Visual (Top-Left):** Clustered column chart — Chasing vs. Defending Win % by `SeasonKey` (with 50% constant line).
- **Top-Right:** Stacked horizontal bar — IPL Titles Won vs. Runners-Up by Franchise.
- **Bottom-Left:** Table — Complete IPL Finals Ledger (2008–2023) with Champion, Target, Venue, DLS flag, and Player of the Match.
- **Bottom-Right:** Callout box — Dataset Coverage Note (2023 metadata gap, 18 metadata-only SO/NR matches).

### Page 2 — Batting & Season Awards (Orange Cap / Sixes / Fastest Fifty)
- **KPI Strip:** Orange Cap Runs (top selected), Total Sixes, Total Fours, Batting Strike Rate (MCC).
- **Top-Left:** Horizontal bar — Orange Cap Winner by Season (`SeasonKey`, `Player`, `Total Runs`, tooltip `Strike Rate` & `Average`).
- **Top-Right:** Horizontal bar — Most Sixes by Season.
- **Bottom-Left:** Horizontal bar — Fastest Fifty by Season (MCC-compliant `Min Balls for Fifty`).
- **Bottom-Right:** Scatter/Matrix — All-Time Top Batters (`Runs` vs. `Strike Rate`, bubble size = `Sixes`, filter `Balls Faced >= 500`).

### Page 3 — Bowling & Phase Pressure (Purple Cap / Dot Balls)
- **KPI Strip:** Bowler-Credited Wickets (`10,781`), Non-Bowler Dismissals (`1,046`), Economy Rate, Legal Dot Ball %.
- **Top-Left:** Horizontal bar — Purple Cap Winner by Season (bowler-credited wickets only, economy tie-break).
- **Top-Right:** Horizontal bar — Most Legal Dot Balls by Season (tooltip `Dot Ball %`).
- **Bottom-Left:** Clustered bar — Phase Comparison (`Powerplay / Middle / Death`): Run Rate, Dot Ball %, Boundary %.
- **Bottom-Right:** Top 15 All-Time Bowlers table (`Wickets`, `Economy`, `Bowling Avg`, `Bowling SR`, `Dot Ball %`).

### Page 4 — Venues, Targets & Toss Strategy
- **KPI Strip:** Canonical Venues (`35`), Highest Target (`264`), Avg 1st-Innings Score (Non-DLS), Toss-Win Match Rate (`2008–2022`).
- **Top-Left:** Horizontal bar — Top 10 Canonical Venues by Matches Hosted (tooltip: City, Avg 1st-Inn Score, Chasing Win %).
- **Top-Right:** Line chart — Highest vs. Lowest Target per Season (two lines for Lowest: All vs. Non-DLS).
- **Bottom-Left:** Dual-line chart — Toss Decision (`Field First %`) vs. `Toss Winner Match Win %` (`2008–2022` metadata subtitle).
- **Bottom-Right:** Bar chart — Top 10 Player of the Match Winners (`2008–2022`).

## 4. Saving Deliverables
Once built in Power BI Desktop, save your report as `powerbi/IPL_Analysis.pbix` and place page screenshots inside `screenshots/`.
