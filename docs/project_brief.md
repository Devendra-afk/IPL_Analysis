# Project Brief — IPL Match & Player Analytics (2008–2023)

## 1. Background & Origin
This project upgrades an early learning/tutorial notebook collection (`Data_Cleaning.ipynb`, `EDA.ipynb`, `ML1NextWave.ipynb`) into a production-structured, portfolio-ready **Data Analysis project** matching the engineering rigor of `Retail_Stores_Analysis` and `Nifty-50 effect`.

## 2. Objective
Deliver a fully reconciled, multi-tool analytics pipeline answering core IPL batting, bowling, chasing, venue, target-setting, and championship questions across **16 seasons (2008–2023)**—while auditing source-level anomalies and correcting every analytical bug present in the original tutorial notebooks.

## 3. Dataset Scope & Transparent Limitations
| Source File | Coverage | Role |
|---|---|---|
| `ball_by_ball_ipl.csv` | 2008–2023 (1,005 matches, 239,693 deliveries) | Core delivery-level facts (runs, wickets, extras, dot balls, targets, winners) |
| `ipl-matches.csv` | 2008–2022 (950 matches) | Match-level metadata (toss, Player of the Match, match stage/Final, umpires, DLS, Super Over, No Result) |

**Documented Source Gaps:**
1. **2023 metadata gap:** `ipl-matches.csv` ends on `2022-05-29`. All 73 IPL 2023 matches lack toss, umpire, and Player of the Match metadata (2023 playoff/Final stages were verified chronologically and the 2023 Final DLS revision is explicitly flagged).
2. **18 metadata-only matches (2008–2022):** 14 Super Over ties and 4 abandoned/no-result matches appear in `ipl-matches.csv` with zero delivery rows in `ball_by_ball_ipl.csv`. They are preserved in `dim_match` (`has_ball_by_ball = 0`) so venue/stage counts remain complete.
3. **1 missing 2023 match:** Match `1359519` (LSG vs CSK, `2023-05-03`) is absent from both source files.

## 4. Single-Responsibility Toolchain
| Layer | Tool | Responsibility |
|---|---|---|
| **Ingestion, Cleaning & Audit** | Python (`pandas`, `numpy`) | Standardization, franchise/venue canonicalization, MCC-compliant feature engineering, star-schema export, automated audit JSON |
| **Statistical & Visual Analysis** | Python (`matplotlib`, `seaborn`, `math`) | 10 publication-grade charts, Wilson 95% CIs, two-sided *z*-tests, tutorial-vs-corrected bias proofs |
| **Relational Warehousing & KPIs** | MySQL 8.0 | Star-schema DDL with PK/FK constraints, CTEs, window functions (`RANK`, `ROW_NUMBER`), and audit queries |
| **Interactive BI Layer** | Power BI Desktop | Star-schema semantic model + 28 reusable DAX measures + 4-page dashboard blueprint |

## 5. Tutorial-to-Portfolio Upgrade Matrix
| Area | Original Tutorial | Upgraded Project |
|---|---|---|
| Venue standardization | Missed `Dr.` period & `Subrata Roy Sahara → MCA Pune` | Unified 35 canonical venues with city & country across both CSVs |
| Team standardization | Missed `Rising Pune Supergiants → Supergiant` | Unified 15 canonical franchises (`DCH` kept separate from `SRH` with rationale) |
| Player names | `.str.title()` mangled `AB de Villiers`, `MS Dhoni`, etc. | Preserved authentic casing (0 raw casing duplicates confirmed) |
| Chasing vs Defending Win % | **Bug:** counted deliveries instead of matches | Fixed to match grain + quantified exact percentage-point bias |
| Fastest Fifty | **Bug:** counted wides via `.cumcount()+1`; raw CSV buggy too | Recomputed MCC-compliant balls faced (wides out, no-balls in) |
| Purple Cap | Counted bowler wickets cleanly in `EDA.ipynb`, no tie-breaker | Verified bowler-credited only (10,781 vs 11,827 total) + economy tie-break |
| Lowest Target Score | Mixed rain-shortened DLS targets with full 20-over games | Added `IsDLS_Effective` flag & dual Normal vs DLS view |
| Match Metadata | Unused | Integrated 2008–2022 toss, Player of the Match, Finals, Super Overs & DLS |
