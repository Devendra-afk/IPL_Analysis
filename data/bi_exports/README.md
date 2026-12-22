# BI Exports (Star Schema)

The 5 compact dimension tables (~367 KB total) are tracked in Git for quick inspection. The large fact table (`fact_deliveries.csv`, ~28.3 MB, `239,693` rows) is excluded via `.gitignore` to keep the repository lightweight.

Regenerate **all 6 tables** in ~10 seconds after placing raw CSVs in `data/raw/`:

```bash
python src/clean_data.py
```

| File | Grain | Rows | Tracked in Git? |
|---|---|---|---|
| `dim_season.csv` | 1 IPL season (2008–2023) | `16` | Yes |
| `dim_team.csv` | 1 canonical franchise | `15` | Yes |
| `dim_venue.csv` | 1 canonical stadium | `35` | Yes |
| `dim_player.csv` | 1 unique player | `693` | Yes |
| `dim_match.csv` | 1 unified match (BBB + metadata-only) | `1,023` | Yes |
| `fact_deliveries.csv` | 1 physical delivery bowled | `239,693` | No (generated locally) |
