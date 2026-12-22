# Analytical Question Bank (20 Questions)

All 20 questions are mapped across the single-responsibility toolchain (Python, MySQL 8.0, Power BI).

| # | Category | Analytical Question | Primary Tooling | Output / Script |
|---|---|---|---|---|
| 1 | Batting | Who won the **Orange Cap** in each IPL season (2008–2023), and at what Strike Rate & Average? | SQL + Python + Power BI | `02_season_awards_and_batting.sql`, Chart `01` |
| 2 | Batting | Who hit the **most sixes** in each IPL season? | SQL + Python + Power BI | `02_season_awards_and_batting.sql`, Chart `02` |
| 3 | Batting | Who scored the **fastest fifty** in each season using MCC-compliant balls faced? | Python + SQL | `02_season_awards_and_batting.sql`, Chart `09` |
| 4 | Batting | How much does the raw CSV `Batter Balls Faced` bug distort fastest-fifty records? | Python | `analyze_ipl.py`, Chart `09`, `dataset_audit.md` |
| 5 | Batting | Who are the all-time top 10/15 IPL run scorers and what share of their runs come from boundaries? | SQL + Python | `02_season_awards_and_batting.sql` |
| 6 | Bowling | Who won the **Purple Cap** each season using bowler-credited wickets only (economy tie-break)? | SQL + Python + Power BI | `03_bowling_and_economy.sql`, Chart `03` |
| 7 | Bowling | How many total dismissals are NOT credited to the bowler (run outs, retired hurt/out, obstructing)? | Python + SQL | `01_data_audit.sql`, `dataset_audit.md` |
| 8 | Bowling | Which bowler delivered the **most legal dot balls** each season, and what % of their balls were dots? | SQL + Python + Power BI | `03_bowling_and_economy.sql`, Chart `04` |
| 9 | Bowling | Who are the all-time top 15 wicket takers by economy, bowling average, and strike rate? | SQL + Python | `03_bowling_and_economy.sql` |
| 10 | Phases | How do run rate, dot-ball %, boundary %, and wickets differ across Powerplay, Middle, and Death overs? | SQL + Python | `03_bowling_and_economy.sql`, `analysis_summary.json` |
| 11 | Targets | What was the **highest target** set in each season? | SQL + Python + Power BI | `05_venues_and_targets.sql`, Chart `05` |
| 12 | Targets | What was the **lowest target** each season — full 20-over matches vs. DLS rain-revised matches? | Python + SQL | `05_venues_and_targets.sql`, Chart `05` |
| 13 | Targets | What are the top 10 highest successful non-DLS run chases in IPL history? | SQL | `05_venues_and_targets.sql` |
| 14 | Teams | How many **IPL titles** and **Final appearances** has each franchise recorded (2008–2023)? | SQL + Python + Power BI | `04_team_titles_and_chasing.sql`, Chart `06` |
| 15 | Strategy | What is the true **match-grain chasing vs. defending win %** each season (vs. the tutorial's delivery-grain bug)? | Python + SQL + Power BI | `04_team_titles_and_chasing.sql`, Chart `07` |
| 16 | Strategy | Is IPL's overall chasing win % statistically different from 50/50 parity? | Python | `analyze_ipl.py` (z-test & Wilson 95% CI) |
| 17 | Teams | Which franchises have the highest **chasing win %**, accounting for sample-size uncertainty (95% CI)? | Python + SQL | `04_team_titles_and_chasing.sql`, Chart `08` |
| 18 | Toss | How did captains' **toss decisions (bat vs. field)** shift between 2008–2013 and 2018–2022? | Python + SQL | `04_team_titles_and_chasing.sql`, Chart `10` |
| 19 | Toss | Does winning the toss translate into a statistically significant match-win advantage (2008–2022)? | Python | `analyze_ipl.py` (z-test & Wilson 95% CI) |
| 20 | Venues | Which **canonical venues** hosted the most IPL matches, and who won the most **Player of the Match** awards (2008–2022)? | SQL + Python + Power BI | `05_venues_and_targets.sql`, Chart `10` |
