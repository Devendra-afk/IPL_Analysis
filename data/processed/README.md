# Processed Data Directory

Generated reproducibly by running:

```bash
python src/clean_data.py
```

| File | Description |
|---|---|
| `ipl_deliveries_clean.csv` | 239,693 standardized ball-by-ball rows with MCC-compliant batter balls, bowler wicket flags, dot-ball flags, phase labels, and unified IDs |
| `ipl_matches_master.csv` | 1,023 unified matches (1,005 with ball-by-ball + 18 Super Over / No-Result metadata-only matches) |
| `data_quality_audit.json` | Machine-readable empirical audit of raw counts, missingness, anomalies, tutorial bug comparisons, and reconciliation checks |

Large processed CSVs are excluded from Git via `.gitignore`; `data_quality_audit.json` and the compact `data/bi_exports/` star-schema tables are retained locally for MySQL and Power BI loading.
