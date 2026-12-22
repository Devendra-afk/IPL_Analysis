# 🏏 IPL Match & Player Analytics (2008–2023)

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Power BI](https://img.shields.io/badge/Power_BI-Star_Schema_&_DAX-yellow.svg?logo=powerbi&logoColor=white)](https://powerbi.microsoft.com/)
[![Pandas](https://img.shields.io/badge/Pandas-3.1-150458.svg?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Status](https://img.shields.io/badge/Status-Analysis_Complete_%C2%B7_BI_Blueprint_Ready-success.svg)]()

An end-to-end **Data Analytics portfolio project** upgrading an early IPL tutorial notebook collection into a reconciled, star-schema analytics pipeline across **16 seasons (2008–2023)**, **1,023 unified matches**, and **239,693 ball-by-ball deliveries**—complete with empirical data auditing, statistical testing, **MySQL 8.0** scripts, an executed **Jupyter EDA notebook**, **10 publication-grade charts**, and a **Power BI** blueprint with **28 DAX measures**.

---

## 📌 Executive Summary & Verified KPIs

| Metric | Verified Value | Scope / Notes |
|---|---|---|
| **Seasons Covered** | **2008–2023 (16 seasons)** | `2007/08 → 2008`, `2009/10 → 2010`, `2020/21 → 2020` |
| **Unified Matches (`dim_match`)** | **1,023** | `1,005` ball-by-ball + `18` metadata-only (`14` Super Overs + `4` No Results) |
| **Total Deliveries (`fact_deliveries`)** | **239,693** | `231,161` legal balls + `8,532` rebowled/illegal deliveries |
| **Total Runs Scored** | **316,292** | `300,185` batter runs + `16,107` extras (`0` variance vs. raw) |
| **Total Boundaries** | **27,208 fours · 11,594 sixes** | Single-season sixes peak: `59` (CH Gayle, 2012) |
| **Total Wickets** | **11,827** | `10,781` bowler-credited + `1,046` non-bowler dismissals |
| **Legal Dot Balls** | **83,657 (36.2%)** | `47.3%` Powerplay · `32.4%` Middle · `28.6%` Death |
| **Canonical Entities** | **15 teams · 35 venues · 693 players** | Rebrands merged (`DD→DC`, `KXIP→PBKS`, `RPS`); `DCH` separate from `SRH` |
| **Chasing Win % (Match Grain)** | **54.53% (548 / 1,005)** | 95% Wilson CI `[51.4%, 57.6%]`, `z = 2.871`, **`p = 0.0041`** |
| **Toss-Win Match Rate (2008–2022)** | **51.69% (489 / 946)** | 95% Wilson CI `[48.5%, 54.9%]`, `z = 1.040`, **`p = 0.298` (Not Sig.)** |

---

## 🛠️ Single-Responsibility Toolchain

| Layer | Technology | Responsibility |
|---|---|---|
| **Cleaning, Audit & Stats** | Python (`pandas`, `numpy`, `math`) | Standardization, franchise/venue canonicalization, MCC-compliant balls faced, star-schema CSV exports, automated JSON audit, Wilson CIs & *z*-tests |
| **Visualization & Notebook** | `matplotlib`, `seaborn`, Jupyter | 10 publication-grade 200-DPI charts & fully executed [`python/notebooks/01_ipl_eda.ipynb`](python/notebooks/01_ipl_eda.ipynb) |
| **Relational Warehouse** | MySQL 8.0 | 6-table star-schema DDL with PK/FK constraints, audit queries, CTEs & window functions (`RANK`, `ROW_NUMBER`) |
| **BI Semantic Layer** | Power BI Desktop | 4-page executive blueprint & 28 verified DAX measures (`USERELATIONSHIP` for role-playing dimensions) |

---

## 🔍 Data Quality Audit & Tutorial Bugs Fixed

Upgrading from the original tutorial notebooks uncovered and fixed **7 concrete data/logic issues**:

1. **Delivery-Grain Chasing Bias (`-1.15 pp`):** Counting ball-by-ball rows instead of matches falsely yielded **`53.38%`** instead of **`54.53%`** (short chases have fewer rows).
2. **Raw `Batter Balls Faced` Bug (`55,692` rows):** The source CSV counted wides and skipped no-balls, altering fastest-fifty records (e.g., `PJ Cummins 2022`: raw `13` → MCC **`14`**; `AC Gilchrist 2009`: `16` → **`17`**; `PC Valthaty 2011`: `24` → **`23`**). Recomputed strictly per MCC Laws.
3. **`.str.title()` Player Name Mangling (`390` names):** Raw names had **0 casing duplicates**, yet `.str.title()` corrupted names like `AB de Villiers → Ab De Villiers` and `AB McDonald → Ab Mcdonald`.
4. **Missed Venue Renames:** Fixed the missing period in `Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium` and merged `Subrata Roy Sahara Stadium → Maharashtra Cricket Association Stadium` (Pune, `51` matches — Top 10!).
5. **Missed Franchise Rename:** Merged `Rising Pune Supergiants → Rising Pune Supergiant` alongside `DD → DC` and `KXIP → PBKS`.
6. **Non-Bowler Dismissals (`1,046`):** Explicitly separated bowler-credited wickets (`10,781`) from run outs, retired hurt/out, and obstructing the field (`1,046`).
7. **21 DLS Rain-Revised Targets:** Flagged all matches where `Target Score ≠ Inn1 Runs + 1` (incl. the **2023 Final, `1370353`**) so rain-shortened targets (`43` in 2014) aren't confused with full 20-over totals (`71`).

> **Coverage Transparency:** `ipl-matches.csv` ends at the 2022 Final, so **73 IPL 2023 matches** lack toss/umpire/Player-of-the-Match metadata (`HasMetadata = 0`). Match `1359519` (LSG vs CSK, `2023-05-03`) is absent from both raw files. Full log: [`docs/dataset_audit.md`](docs/dataset_audit.md).

---

## 📊 Key Visual Highlights (`outputs/charts/`)

### Orange Cap & Fastest Fifty (MCC-Compliant)
![Orange Cap by Season](outputs/charts/01_orange_cap_by_season.png)
![Fastest Fifty by Season](outputs/charts/09_fastest_fifty_by_season.png)

### Purple Cap & Most Legal Dot Balls
![Purple Cap by Season](outputs/charts/03_purple_cap_by_season.png)
![Most Legal Dot Balls](outputs/charts/04_most_dot_balls_by_season.png)

### DLS-Aware Target Extremes & Championships
![Highest and Lowest Targets with DLS](outputs/charts/05_targets_highest_lowest_dls.png)
![IPL Titles and Finals](outputs/charts/06_ipl_titles_and_finals.png)

### Chasing Advantage (Grain Fix) & Venues / Toss Strategy
![Chasing vs Defending Win %](outputs/charts/07_chasing_vs_defending_by_season.png)
![Top Venues and Toss Impact](outputs/charts/10_venues_and_toss_impact.png)

*(Also included: [`02_most_sixes_by_season.png`](outputs/charts/02_most_sixes_by_season.png) and [`08_chasing_win_pct_by_team.png`](outputs/charts/08_chasing_win_pct_by_team.png).)*

---

## 📁 Repository Structure

```text
IPL Analysis/
├── .gitignore
├── README.md
├── requirements.txt
├── data/
│   ├── raw/                              # ball_by_ball_ipl.csv & ipl-matches.csv (gitignored)
│   ├── processed/                        # Cleaned CSVs + data_quality_audit.json
│   └── bi_exports/                       # 5 compact dims tracked; fact_deliveries.csv generated by clean_data.py
├── src/
│   ├── clean_data.py                     # Cleaning, integration, audit & star-schema export
│   └── analyze_ipl.py                    # Statistical engine & 10 publication-grade charts
├── python/notebooks/
│   └── 01_ipl_eda.ipynb                  # Fully executed end-to-end EDA notebook
├── sql/
│   ├── 00_database_setup.sql             # Star-schema DDL, PK/FK constraints & LOAD DATA
│   ├── 01_data_audit.sql                 # Coverage, integrity & grain-bug reconciliation
│   ├── 02_season_awards_and_batting.sql  # Orange Cap, Sixes, Fastest Fifty & All-Time Batters
│   ├── 03_bowling_and_economy.sql        # Purple Cap, Legal Dot Balls, Bowlers & Phases
│   ├── 04_team_titles_and_chasing.sql    # Titles, Finals, Chasing Win % & Toss Impact
│   └── 05_venues_and_targets.sql         # Canonical Venues, DLS Targets & Player of Match
├── outputs/
│   ├── analysis_summary.json             # Complete verified JSON results
│   └── charts/                           # 10 PNG charts
├── powerbi/
│   ├── DAX_Measures.md                   # 28 reusable DAX measures with benchmarks
│   └── dashboard_blueprint.md            # 4-page Power BI Desktop design & relationships
├── docs/
│   ├── project_brief.md                  # Scope, limitations & tutorial upgrade matrix
│   ├── dataset_audit.md                  # Empirical data audit & bug log
│   ├── schema_design.md                  # Star-schema ERD (Mermaid) & data dictionary
│   ├── question_bank.md                  # 20 analytical questions mapped to tools
│   └── insights.md                       # Verified findings & cricket strategy takeaways
└── screenshots/                          # Power BI dashboard screenshots (add after building .pbix)
```

---

## 🚀 How to Reproduce

### 1. Place Raw Data
Copy `ball_by_ball_ipl.csv` (2008–2023) and `ipl-matches.csv` (2008–2022) into `data/raw/`.

### 2. Run the Python Pipeline
```bash
pip install -r requirements.txt
python src/clean_data.py
python src/analyze_ipl.py
```

### 3. Run the SQL Scripts (MySQL 8.0)
Execute `sql/00_database_setup.sql` (uncommenting the `LOAD DATA LOCAL INFILE` block with your local path), then run `01` through `05` sequentially.

### 4. Explore Notebook & Power BI
- Open [`python/notebooks/01_ipl_eda.ipynb`](python/notebooks/01_ipl_eda.ipynb) for the executed analysis walkthrough.
- Follow [`powerbi/dashboard_blueprint.md`](powerbi/dashboard_blueprint.md) and [`powerbi/DAX_Measures.md`](powerbi/DAX_Measures.md) to load `data/bi_exports/` into Power BI Desktop.

---

## Documentation
- [Project Brief](docs/project_brief.md)
- [Dataset Audit & Tutorial Bug Log](docs/dataset_audit.md)
- [Star Schema Design](docs/schema_design.md)
- [Analytical Question Bank](docs/question_bank.md)
- [Findings & Insights Report](docs/insights.md)
- [Power BI DAX Measures](powerbi/DAX_Measures.md)
- [Power BI Dashboard Blueprint](powerbi/dashboard_blueprint.md)

---

## Author
**Devendra** · *Data Analyst Portfolio* — [GitHub @Devendra-afk](https://github.com/Devendra-afk)
