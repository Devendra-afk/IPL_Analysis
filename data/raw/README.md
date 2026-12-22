# Raw Data Directory

Raw CSVs are excluded from Git via `.gitignore`. Place the two untouched source files here before running `python src/clean_data.py`:

| File | Coverage | Rows | Columns | Where to Obtain |
|---|---|---|---|---|
| `ball_by_ball_ipl.csv` | 2008–2023 | 239,693 | 34 (+ unnamed index) | IPL ball-by-ball dataset (Kaggle / Cricsheet-derived) |
| `ipl-matches.csv` | 2008–2022 | 950 | 20 | IPL Complete Dataset 2008–2022 (Kaggle / Cricsheet-derived) |

> **Source Attribution:** Both files originate from publicly available [Cricsheet](https://cricsheet.org/) match logs redistributed via Kaggle IPL datasets (e.g., *IPL Complete Dataset 2008–2022* and *IPL Ball-by-Ball 2008–2023*).

## Known Source Coverage Gaps (Transparently Handled)
- **2023 Match Metadata Gap:** `ipl-matches.csv` ends at the 2022 Final (`2022-05-29`). The 73 IPL 2023 matches in `ball_by_ball_ipl.csv` therefore have `NULL` values for `toss_winner`, `toss_decision`, `player_of_match`, `umpire1`, `umpire2`, and `won_by` (except `final_flag` verified on `2023-05-29`, `Match ID 1370353`).
- **18 Metadata-Only Matches (2008–2022):** 14 Super Over ties and 4 abandoned/no-result matches appear in `ipl-matches.csv` but have zero delivery rows in `ball_by_ball_ipl.csv`. They are preserved in `dim_match` / `ipl_matches_master.csv` with `has_ball_by_ball = 0`.
- **1 Missing 2023 Match:** Match `1359519` (LSG vs CSK, `2023-05-03`, abandoned due to rain) is absent from both files.
- **Redundant Legacy Files Excluded:** `IPL Matches 2008-2020.csv` (strictly older subset of `ipl-matches.csv`) and `kohli_ipl.csv` (tutorial slice) are intentionally excluded.
