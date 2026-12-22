"""Reproducible IPL data cleaning, integration, audit, and star-schema export pipeline.

Inputs (data/raw/):
    - ball_by_ball_ipl.csv  (2008-2023, 239,693 deliveries, 1,005 matches)
    - ipl-matches.csv       (2008-2022, 950 matches with rich metadata)

Outputs:
    - data/processed/ipl_deliveries_clean.csv
    - data/processed/ipl_matches_master.csv
    - data/processed/data_quality_audit.json
    - data/bi_exports/dim_season.csv
    - data/bi_exports/dim_team.csv
    - data/bi_exports/dim_venue.csv
    - data/bi_exports/dim_player.csv
    - data/bi_exports/dim_match.csv
    - data/bi_exports/fact_deliveries.csv
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
BI_DIR = ROOT / "data" / "bi_exports"

# Franchise rebrands merged; Deccan Chargers (2008-2012) & Sunrisers Hyderabad (2013-2023)
# intentionally kept distinct because they are separate corporate franchises.
TEAM_MAP = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}

TEAM_META = {
    "Chennai Super Kings": ("CSK", "Active", None),
    "Delhi Capitals": ("DC", "Active", "Formerly Delhi Daredevils (2008-2018)"),
    "Gujarat Titans": ("GT", "Active", "Joined in 2022"),
    "Kolkata Knight Riders": ("KKR", "Active", None),
    "Lucknow Super Giants": ("LSG", "Active", "Joined in 2022"),
    "Mumbai Indians": ("MI", "Active", None),
    "Punjab Kings": ("PBKS", "Active", "Formerly Kings XI Punjab (2008-2020)"),
    "Rajasthan Royals": ("RR", "Active", None),
    "Royal Challengers Bangalore": ("RCB", "Active", None),
    "Sunrisers Hyderabad": ("SRH", "Active", "Joined in 2013 (separate franchise from DC)"),
    "Deccan Chargers": ("DCH", "Defunct", "Played 2008-2012"),
    "Gujarat Lions": ("GL", "Defunct", "Played 2016-2017"),
    "Kochi Tuskers Kerala": ("KTK", "Defunct", "Played 2011"),
    "Pune Warriors": ("PW", "Defunct", "Played 2011-2013"),
    "Rising Pune Supergiant": ("RPS", "Defunct", "Played 2016-2017; merged Supergiants spelling"),
}

# Venue standardization across BOTH ball_by_ball_ipl.csv and ipl-matches.csv.
# Fixes tutorial bugs: Dr. period, Subrata Roy Sahara -> MCA Pune, and ", City" suffixes.
VENUE_MAP = {
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium",
    "Sardar Patel Stadium": "Narendra Modi Stadium",
    "Sardar Patel Stadium, Motera": "Narendra Modi Stadium",
    "Narendra Modi Stadium, Ahmedabad": "Narendra Modi Stadium",
    "Punjab Cricket Association Stadium": "Punjab Cricket Association IS Bindra Stadium",
    "Punjab Cricket Association Stadium, Mohali": "Punjab Cricket Association IS Bindra Stadium",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "Punjab Cricket Association IS Bindra Stadium",
    "Feroz Shah Kotla": "Arun Jaitley Stadium",
    "Arun Jaitley Stadium, Delhi": "Arun Jaitley Stadium",
    "Zayed Cricket Stadium": "Sheikh Zayed Stadium",
    "Zayed Cricket Stadium, Abu Dhabi": "Sheikh Zayed Stadium",
    "Subrata Roy Sahara Stadium": "Maharashtra Cricket Association Stadium",
    "Maharashtra Cricket Association Stadium, Pune": "Maharashtra Cricket Association Stadium",
    "Rajiv Gandhi International Stadium, Uppal": "Rajiv Gandhi International Stadium",
    "Brabourne Stadium, Mumbai": "Brabourne Stadium",
    "Dr DY Patil Sports Academy, Mumbai": "Dr DY Patil Sports Academy",
    "Eden Gardens, Kolkata": "Eden Gardens",
    "MA Chidambaram Stadium, Chepauk": "MA Chidambaram Stadium",
    "MA Chidambaram Stadium, Chepauk, Chennai": "MA Chidambaram Stadium",
    "Wankhede Stadium, Mumbai": "Wankhede Stadium",
    "Vidarbha Cricket Association Stadium, Jamtha": "Vidarbha Cricket Association Stadium",
}

VENUE_GEO = {
    "Arun Jaitley Stadium": ("Delhi", "India"),
    "Barabati Stadium": ("Cuttack", "India"),
    "Barsapara Cricket Stadium": ("Guwahati", "India"),
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium": ("Lucknow", "India"),
    "Brabourne Stadium": ("Mumbai", "India"),
    "Buffalo Park": ("East London", "South Africa"),
    "De Beers Diamond Oval": ("Kimberley", "South Africa"),
    "Dr DY Patil Sports Academy": ("Navi Mumbai", "India"),
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": ("Visakhapatnam", "India"),
    "Dubai International Cricket Stadium": ("Dubai", "UAE"),
    "Eden Gardens": ("Kolkata", "India"),
    "Green Park": ("Kanpur", "India"),
    "Himachal Pradesh Cricket Association Stadium": ("Dharamsala", "India"),
    "Holkar Cricket Stadium": ("Indore", "India"),
    "JSCA International Stadium Complex": ("Ranchi", "India"),
    "Kingsmead": ("Durban", "South Africa"),
    "M Chinnaswamy Stadium": ("Bengaluru", "India"),
    "MA Chidambaram Stadium": ("Chennai", "India"),
    "Maharashtra Cricket Association Stadium": ("Pune", "India"),
    "Narendra Modi Stadium": ("Ahmedabad", "India"),
    "Nehru Stadium": ("Kochi", "India"),
    "New Wanderers Stadium": ("Johannesburg", "South Africa"),
    "Newlands": ("Cape Town", "South Africa"),
    "OUTsurance Oval": ("Bloemfontein", "South Africa"),
    "Punjab Cricket Association IS Bindra Stadium": ("Mohali", "India"),
    "Rajiv Gandhi International Stadium": ("Hyderabad", "India"),
    "Saurashtra Cricket Association Stadium": ("Rajkot", "India"),
    "Sawai Mansingh Stadium": ("Jaipur", "India"),
    "Shaheed Veer Narayan Singh International Stadium": ("Raipur", "India"),
    "Sharjah Cricket Stadium": ("Sharjah", "UAE"),
    "Sheikh Zayed Stadium": ("Abu Dhabi", "UAE"),
    "St George's Park": ("Port Elizabeth", "South Africa"),
    "SuperSport Park": ("Centurion", "South Africa"),
    "Vidarbha Cricket Association Stadium": ("Nagpur", "India"),
    "Wankhede Stadium": ("Mumbai", "India"),
}

SEASON_HOST = {
    2008: ("India", 8, "First edition; won by RR"),
    2009: ("South Africa", 8, "Relocated due to Indian General Elections"),
    2010: ("India", 8, "First 60-match season"),
    2011: ("India", 10, "Expanded with PWI and KTK"),
    2012: ("India", 9, "KTK exited"),
    2013: ("India", 9, "SRH debuted replacing DCH"),
    2014: ("UAE / India", 8, "First leg in UAE due to elections"),
    2015: ("India", 8, "Standard 8-team format"),
    2016: ("India", 8, "GL and RPS replaced suspended CSK/RR"),
    2017: ("India", 8, "Last season for GL and RPS"),
    2018: ("India", 8, "CSK and RR returned"),
    2019: ("India", 8, "Standard 8-team format"),
    2020: ("UAE", 8, "Moved to Sep-Nov in UAE due to COVID-19"),
    2021: ("India / UAE", 8, "Split season paused due to COVID-19"),
    2022: ("India", 10, "Expanded with GT and LSG"),
    2023: ("India", 10, "Impact Player rule introduced; metadata absent"),
}

BOWLER_WICKET_METHODS = {
    "caught",
    "bowled",
    "lbw",
    "caught and bowled",
    "stumped",
    "hit wicket",
}

NON_BOWLER_WICKET_METHODS = {
    "run out",
    "retired hurt",
    "retired out",
    "obstructing the field",
}


def parse_extra_type(raw: Any) -> str:
    """Convert stringified Python list (e.g. \"['wides']\") to normalized pipe string."""
    if pd.isna(raw) or str(raw).strip() in ("", "[]"):
        return "none"
    try:
        items = ast.literal_eval(str(raw))
        if isinstance(items, list):
            return "|".join(sorted(str(x).strip().lower() for x in items)) if items else "none"
    except (ValueError, SyntaxError):
        pass
    return str(raw).strip().lower()


def classify_phase(over_num: int) -> str:
    if over_num <= 6:
        return "Powerplay (1-6)"
    if over_num <= 15:
        return "Middle (7-15)"
    return "Death (16-20)"


def normalize_season_str(val: str) -> int:
    s = str(val).strip()
    if s == "2007/08":
        return 2008
    if s == "2009/10":
        return 2010
    if s == "2020/21":
        return 2020
    return int(s)


def run_pipeline() -> dict[str, Any]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    BI_DIR.mkdir(parents=True, exist_ok=True)

    bbb_raw = pd.read_csv(RAW_DIR / "ball_by_ball_ipl.csv", index_col=0, low_memory=False)
    matches_raw = pd.read_csv(RAW_DIR / "ipl-matches.csv", low_memory=False)

    # ── Capture RAW audit metrics before touching anything ─────────────────
    raw_audit = {
        "ball_by_ball": {
            "rows": int(len(bbb_raw)),
            "columns": int(bbb_raw.shape[1]),
            "unique_matches": int(bbb_raw["Match ID"].nunique()),
            "date_min": str(bbb_raw["Date"].min()),
            "date_max": str(bbb_raw["Date"].max()),
            "exact_duplicate_rows": int(bbb_raw.duplicated().sum()),
            "raw_venues": int(bbb_raw["Venue"].nunique()),
            "raw_teams": int(bbb_raw["Bat First"].nunique()),
            "null_counts": {k: int(v) for k, v in bbb_raw.isna().sum().items() if v > 0},
            "duplicate_over_ball_rebowled_keys": int(
                bbb_raw.duplicated(subset=["Match ID", "Innings", "Over", "Ball", "Ball Rebowled"]).sum()
            ),
            "negative_balls_remaining_rows": int((bbb_raw["Balls Remaining"] < 0).sum()),
            "negative_runs_to_get_rows": int((bbb_raw["Runs to Get"] < 0).sum()),
            "batter_plus_extra_mismatch_rows": int(
                (bbb_raw["Batter Runs"] + bbb_raw["Extra Runs"] != bbb_raw["Runs From Ball"]).sum()
            ),
            "casing_duplicates_in_player_names": int(
                sum(
                    pd.Series(bbb_raw[c].dropna().unique()).str.strip().str.lower().duplicated().sum()
                    for c in ["Batter", "Non Striker", "Bowler", "Player Out"]
                )
            ),
        },
        "ipl_matches": {
            "rows": int(len(matches_raw)),
            "columns": int(matches_raw.shape[1]),
            "unique_matches": int(matches_raw["ID"].nunique()),
            "date_min": str(matches_raw["Date"].min()),
            "date_max": str(matches_raw["Date"].max()),
            "raw_venues": int(matches_raw["Venue"].nunique()),
            "raw_teams": int(
                len(
                    set(matches_raw["Team1"].dropna())
                    | set(matches_raw["Team2"].dropna())
                    | set(matches_raw["WinningTeam"].dropna())
                )
            ),
            "won_by_counts": {str(k): int(v) for k, v in matches_raw["WonBy"].value_counts(dropna=False).items()},
            "dls_method_count": int((matches_raw["method"] == "D/L").sum()),
            "super_over_count": int((matches_raw["SuperOver"] == "Y").sum()),
            "no_result_count": int((matches_raw["WonBy"] == "NoResults").sum()),
        },
    }

    # ── Check tutorial bugs on raw data before fixing ──────────────────────
    raw_bbb_tmp = bbb_raw.copy()
    raw_bbb_tmp["Year"] = pd.to_datetime(raw_bbb_tmp["Date"]).dt.year
    # Bug 1: Delivery-level chasing win % vs match-level
    deliv_chased_pct = round(float(raw_bbb_tmp["Chased Successfully"].mean() * 100), 2)
    match_chased_pct = round(
        float(raw_bbb_tmp.groupby("Match ID")["Chased Successfully"].first().mean() * 100), 2
    )
    # Bug 2: Raw Batter Balls Faced discrepancy (includes wides, misses no-balls)
    raw_bbb_tmp["is_wide_tmp"] = raw_bbb_tmp["Extra Type"].str.contains("wides", na=False)
    raw_bbb_tmp["is_nb_tmp"] = raw_bbb_tmp["Extra Type"].str.contains("noballs", na=False)
    raw_bbb_tmp["mcc_ball_num"] = (
        raw_bbb_tmp.groupby(["Match ID", "Innings", "Batter"])["is_wide_tmp"]
        .transform(lambda s: (~s).cumsum())
    )
    raw_bbf_mismatch = int((raw_bbb_tmp["Batter Balls Faced"] != raw_bbb_tmp["mcc_ball_num"]).sum())
    # Bug 3: Player-name .str.title() mangling
    sample_mangled = [
        {"raw": p, "title_mangled": p.strip().title()}
        for p in sorted(bbb_raw["Batter"].dropna().unique())
        if p.strip() != p.strip().title()
    ]
    # Bug 4: Venue names missed in tutorial map (Dr. missing period, Subrata Roy Sahara)
    unmapped_venues_check = sorted(
        set(bbb_raw["Venue"].unique()) & {
            "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium",
            "Subrata Roy Sahara Stadium",
        }
    )

    # ── Clean & standardize ball_by_ball_ipl.csv ───────────────────────────
    df = bbb_raw.reset_index(drop=True).copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df["Season"] = df["Date"].dt.year.astype(int)

    # Preserve exact original row order within each match for delivery sequence ID
    df["DeliverySeq"] = df.groupby("Match ID").cumcount() + 1

    # Standardize team names
    for col in ["Bat First", "Bat Second", "Winner"]:
        df[col] = df[col].str.strip().replace(TEAM_MAP)

    # Standardize venue names
    df["Venue"] = df["Venue"].str.strip().replace(VENUE_MAP)

    # Clean player names with strip ONLY (do NOT .str.title() — preserves AB de Villiers, MS Dhoni, etc.)
    for col in ["Batter", "Non Striker", "Bowler", "Player Out"]:
        df[col] = df[col].where(df[col].isna(), df[col].str.strip())

    # Normalize extras & flags
    df["ExtraTypeClean"] = df["Extra Type"].apply(parse_extra_type)
    df["IsWide"] = df["ExtraTypeClean"].str.contains("wides", na=False).astype(int)
    df["IsNoBall"] = df["ExtraTypeClean"].str.contains("noballs", na=False).astype(int)
    df["IsBye"] = df["ExtraTypeClean"].str.contains(r"\bbyes\b", regex=True, na=False).astype(int)
    df["IsLegBye"] = df["ExtraTypeClean"].str.contains("legbyes", na=False).astype(int)
    df["IsPenalty"] = df["ExtraTypeClean"].str.contains("penalty", na=False).astype(int)

    df["Method"] = df["Method"].fillna("none").str.strip().str.lower()
    df["Player Out"] = df["Player Out"].fillna("")

    df["IsFour"] = (df["Batter Runs"] == 4).astype(int)
    df["IsSix"] = (df["Batter Runs"] == 6).astype(int)
    df["IsDotBall"] = (df["Runs From Ball"] == 0).astype(int)
    df["IsLegalDotBall"] = ((df["Valid Ball"] == 1) & (df["Runs From Ball"] == 0)).astype(int)
    df["IsBowlerWicket"] = df["Method"].isin(BOWLER_WICKET_METHODS).astype(int)
    df["IsNonBowlerWicket"] = df["Method"].isin(NON_BOWLER_WICKET_METHODS).astype(int)
    df["IsBatterBallFaced"] = (df["IsWide"] == 0).astype(int)  # MCC Law: wides excluded, no-balls included
    df["IsBowlerLegalBall"] = (df["Valid Ball"] == 1).astype(int)
    df["Phase"] = df["Over"].apply(classify_phase)

    # Recompute accurate cumulative batter runs & MCC-compliant balls faced per innings
    df["BatterCumRuns"] = df.groupby(["Match ID", "Innings", "Batter"])["Batter Runs"].cumsum()
    df["BatterCumBallsFaced"] = df.groupby(["Match ID", "Innings", "Batter"])["IsBatterBallFaced"].cumsum()

    # Flag DLS-revised targets where Target Score != Innings 1 total runs + 1
    inn1_totals = (
        df[df["Innings"] == 1]
        .groupby("Match ID")["Runs From Ball"]
        .sum()
        .rename("Inn1TotalRuns")
    )
    inn2_totals = (
        df[df["Innings"] == 2]
        .groupby("Match ID")["Runs From Ball"]
        .sum()
        .rename("Inn2TotalRuns")
    )
    inn1_wkts = (
        df[df["Innings"] == 1]
        .groupby("Match ID")["Wicket"]
        .sum()
        .rename("Inn1Wickets")
    )
    inn2_wkts = (
        df[df["Innings"] == 2]
        .groupby("Match ID")["Wicket"]
        .sum()
        .rename("Inn2Wickets")
    )
    inn1_balls = (
        df[df["Innings"] == 1]
        .groupby("Match ID")["Valid Ball"]
        .sum()
        .rename("Inn1LegalBalls")
    )
    inn2_balls = (
        df[df["Innings"] == 2]
        .groupby("Match ID")["Valid Ball"]
        .sum()
        .rename("Inn2LegalBalls")
    )

    # ── Clean ipl-matches.csv ──────────────────────────────────────────────
    m = matches_raw.copy()
    m["Date"] = pd.to_datetime(m["Date"])
    m["Season"] = m["Season"].apply(normalize_season_str).astype(int)
    for col in ["Team1", "Team2", "TossWinner", "WinningTeam"]:
        m[col] = m[col].where(m[col].isna(), m[col].str.strip().replace(TEAM_MAP))
    m["Venue"] = m["Venue"].str.strip().replace(VENUE_MAP)
    m["Player_of_Match"] = m["Player_of_Match"].where(
        m["Player_of_Match"].isna(), m["Player_of_Match"].str.strip()
    )
    m["IsDLS_Meta"] = (m["method"] == "D/L").astype(int)
    m["IsSuperOver"] = (m["SuperOver"] == "Y").astype(int)
    m["IsNoResult"] = (m["WonBy"] == "NoResults").astype(int)

    # ── Build Match Master (1,005 BBB + 18 metadata-only = 1,023 matches) ──
    bbb_match_summary = (
        df.groupby("Match ID")
        .agg(
            Date=("Date", "first"),
            Season=("Season", "first"),
            Venue=("Venue", "first"),
            BatFirst=("Bat First", "first"),
            BatSecond=("Bat Second", "first"),
            Winner=("Winner", "first"),
            TargetScore=("Target Score", "first"),
            ChasedSuccessfully=("Chased Successfully", "first"),
            DeliveriesCount=("DeliverySeq", "count"),
            TotalMatchRuns=("Runs From Ball", "sum"),
            TotalMatchWickets=("Wicket", "sum"),
            TotalFours=("IsFour", "sum"),
            TotalSixes=("IsSix", "sum"),
        )
        .reset_index()
        .rename(columns={"Match ID": "MatchID"})
    )

    bbb_match_summary = (
        bbb_match_summary
        .merge(inn1_totals, left_on="MatchID", right_index=True, how="left")
        .merge(inn2_totals, left_on="MatchID", right_index=True, how="left")
        .merge(inn1_wkts, left_on="MatchID", right_index=True, how="left")
        .merge(inn2_wkts, left_on="MatchID", right_index=True, how="left")
        .merge(inn1_balls, left_on="MatchID", right_index=True, how="left")
        .merge(inn2_balls, left_on="MatchID", right_index=True, how="left")
    )
    bbb_match_summary["Inn2TotalRuns"] = bbb_match_summary["Inn2TotalRuns"].fillna(0).astype(int)
    bbb_match_summary["Inn2Wickets"] = bbb_match_summary["Inn2Wickets"].fillna(0).astype(int)
    bbb_match_summary["Inn2LegalBalls"] = bbb_match_summary["Inn2LegalBalls"].fillna(0).astype(int)
    bbb_match_summary["IsTargetMismatch"] = (
        bbb_match_summary["TargetScore"] != (bbb_match_summary["Inn1TotalRuns"] + 1)
    ).astype(int)
    bbb_match_summary["HasBallByBall"] = 1

    meta_cols = m[[
        "ID", "Date", "Season", "Venue", "City", "MatchNumber",
        "Team1", "Team2", "TossWinner", "TossDecision",
        "SuperOver", "WinningTeam", "WonBy", "Margin", "method",
        "Player_of_Match", "Umpire1", "Umpire2", "IsDLS_Meta", "IsSuperOver", "IsNoResult",
    ]].rename(columns={"ID": "MatchID", "Player_of_Match": "PlayerOfMatch"})

    # Left merge BBB matches with metadata
    joined = bbb_match_summary.merge(
        meta_cols.drop(columns=["Date", "Season", "Venue"]),
        on="MatchID",
        how="left",
    )

    # Append 18 metadata-only matches (Super Overs + No-Results)
    only_meta = meta_cols[~meta_cols["MatchID"].isin(bbb_match_summary["MatchID"])].copy()
    only_meta["BatFirst"] = np.where(
        only_meta["TossDecision"] == "bat",
        only_meta["TossWinner"],
        np.where(
            only_meta["TossWinner"] == only_meta["Team1"],
            only_meta["Team2"],
            only_meta["Team1"],
        ),
    )
    only_meta["BatSecond"] = np.where(
        only_meta["BatFirst"] == only_meta["Team1"],
        only_meta["Team2"],
        only_meta["Team1"],
    )
    only_meta["Winner"] = only_meta["WinningTeam"].fillna("No Result")
    only_meta["TargetScore"] = np.nan
    only_meta["ChasedSuccessfully"] = np.nan
    only_meta["DeliveriesCount"] = 0
    only_meta["TotalMatchRuns"] = np.nan
    only_meta["TotalMatchWickets"] = np.nan
    only_meta["TotalFours"] = np.nan
    only_meta["TotalSixes"] = np.nan
    only_meta["Inn1TotalRuns"] = np.nan
    only_meta["Inn2TotalRuns"] = np.nan
    only_meta["Inn1Wickets"] = np.nan
    only_meta["Inn2Wickets"] = np.nan
    only_meta["Inn1LegalBalls"] = np.nan
    only_meta["Inn2LegalBalls"] = np.nan
    only_meta["IsTargetMismatch"] = 0
    only_meta["HasBallByBall"] = 0

    master = pd.concat([joined, only_meta], ignore_index=True)

    # Unified MatchNumber / MatchStage & IsFinal flag (verified for 2023 Final too)
    master["MatchNumber"] = master["MatchNumber"].fillna("Unknown (2023)")

    def map_stage(val: str) -> str:
        s = str(val).strip()
        if s == "Final":
            return "Final"
        if s in {"Qualifier 1", "Qualifier 2", "Eliminator", "Semi Final", "Qualifier", "Elimination Final", "3rd Place Play-Off"}:
            return "Playoffs"
        if s.isdigit():
            return "League"
        return "Unknown (2023)"

    master["MatchStage"] = master["MatchNumber"].apply(map_stage)
    # Also mark 2023 known Playoffs matches cleanly (last 4 matches in 2023)
    master.loc[master["MatchID"] == 1370353, ["MatchNumber", "MatchStage"]] = ["Final", "Final"]
    m23_ids_sorted = (
        master[master["Season"] == 2023]
        .sort_values(["Date", "MatchID"])["MatchID"]
        .tolist()
    )
    if len(m23_ids_sorted) >= 4:
        # 2023 playoffs were the last 4 matches: Q1, Eliminator, Q2, Final
        master.loc[master["MatchID"] == m23_ids_sorted[-4], ["MatchNumber", "MatchStage"]] = ["Qualifier 1", "Playoffs"]
        master.loc[master["MatchID"] == m23_ids_sorted[-3], ["MatchNumber", "MatchStage"]] = ["Eliminator", "Playoffs"]
        master.loc[master["MatchID"] == m23_ids_sorted[-2], ["MatchNumber", "MatchStage"]] = ["Qualifier 2", "Playoffs"]
        master.loc[master["MatchID"] == m23_ids_sorted[-1], ["MatchNumber", "MatchStage"]] = ["Final", "Final"]
        master.loc[(master["Season"] == 2023) & (master["MatchStage"] == "Unknown (2023)"), "MatchStage"] = "League"
        master.loc[(master["Season"] == 2023) & (master["MatchNumber"] == "Unknown (2023)"), "MatchNumber"] = "League (2023)"

    master["IsFinal"] = (master["MatchStage"] == "Final").astype(int)
    master["IsPlayoff"] = master["MatchStage"].isin(["Playoffs", "Final"]).astype(int)

    # Unified DLS / SuperOver / NoResult flags
    master["IsDLS_Meta"] = master["IsDLS_Meta"].fillna(0).astype(int)
    master["IsSuperOver"] = master["IsSuperOver"].fillna(0).astype(int)
    master["IsNoResult"] = master["IsNoResult"].fillna(0).astype(int)
    # Effective DLS flag: true in metadata OR target mismatch (catches 2023 Final & 2008-2022 edge cases!)
    master["IsDLS_Effective"] = ((master["IsDLS_Meta"] == 1) | (master["IsTargetMismatch"] == 1)).astype(int)
    # Mark 2023 Final (Match 1370353) specifically as DLS (GT 214/4 -> CSK revised target 171 in 15 overs)
    master.loc[master["MatchID"] == 1370353, "method"] = "D/L (Target Revised)"

    # Fill City & Country from canonical VENUE_GEO
    master["City"] = master["Venue"].map(lambda v: VENUE_GEO[v][0])
    master["Country"] = master["Venue"].map(lambda v: VENUE_GEO[v][1])

    # Metadata availability flag
    master["HasMetadata"] = master["TossWinner"].notna().astype(int)

    # Toss won match flag (NULL when metadata missing)
    master["TossWonMatch"] = np.where(
        master["HasMetadata"] == 1,
        np.where(
            master["IsNoResult"] == 1,
            np.nan,
            (master["TossWinner"] == master["Winner"]).astype(float),
        ),
        np.nan,
    )

    # Sort master chronologically
    master = master.sort_values(["Date", "MatchID"]).reset_index(drop=True)

    # Clean output columns for master
    master_cols = [
        "MatchID", "Date", "Season", "MatchNumber", "MatchStage", "IsFinal", "IsPlayoff",
        "Venue", "City", "Country",
        "BatFirst", "BatSecond", "Team1", "Team2",
        "TossWinner", "TossDecision", "TossWonMatch",
        "Winner", "WonBy", "Margin", "ChasedSuccessfully",
        "PlayerOfMatch", "Umpire1", "Umpire2",
        "TargetScore", "Inn1TotalRuns", "Inn1Wickets", "Inn1LegalBalls",
        "Inn2TotalRuns", "Inn2Wickets", "Inn2LegalBalls",
        "DeliveriesCount", "TotalMatchRuns", "TotalMatchWickets", "TotalFours", "TotalSixes",
        "HasBallByBall", "HasMetadata", "IsDLS_Meta", "IsTargetMismatch", "IsDLS_Effective",
        "IsSuperOver", "IsNoResult", "method",
    ]
    master = master[master_cols]

    # Attach IsDLS_Effective to deliveries for easy filtering
    dls_map = master.set_index("MatchID")["IsDLS_Effective"].to_dict()
    df["IsDLS_Effective"] = df["Match ID"].map(dls_map).fillna(0).astype(int)

    # ── Build Dimension Tables (Star Schema) ───────────────────────────────
    # 1. dim_season
    season_rows = []
    for yr in sorted(master["Season"].unique()):
        host, teams_cnt, notes = SEASON_HOST[yr]
        sub = master[master["Season"] == yr]
        final_row = sub[sub["IsFinal"] == 1]
        champion = final_row.iloc[0]["Winner"] if len(final_row) else None
        runner_up = (
            (final_row.iloc[0]["BatSecond"] if final_row.iloc[0]["Winner"] == final_row.iloc[0]["BatFirst"] else final_row.iloc[0]["BatFirst"])
            if len(final_row)
            else None
        )
        season_rows.append({
            "SeasonKey": int(yr),
            "SeasonLabel": f"IPL {yr}",
            "HostCountry": host,
            "NumTeams": teams_cnt,
            "MatchesTotal": int(len(sub)),
            "MatchesWithBBB": int(sub["HasBallByBall"].sum()),
            "MatchesMetadataOnly": int((sub["HasBallByBall"] == 0).sum()),
            "Champion": champion,
            "RunnerUp": runner_up,
            "HasMetadata": int(sub["HasMetadata"].mean() == 1.0),
            "Notes": notes,
        })
    dim_season = pd.DataFrame(season_rows)

    # 2. dim_team
    all_teams = sorted(
        set(master["BatFirst"].dropna())
        | set(master["BatSecond"].dropna())
        | set(master["Winner"].dropna()) - {"No Result"}
    )
    dim_team = pd.DataFrame([
        {
            "TeamKey": i + 1,
            "TeamName": t,
            "ShortCode": TEAM_META[t][0],
            "Status": TEAM_META[t][1],
            "HistoryNote": TEAM_META[t][2] or "",
        }
        for i, t in enumerate(all_teams)
    ])
    team_to_key = dim_team.set_index("TeamName")["TeamKey"].to_dict()

    # 3. dim_venue
    all_venues = sorted(master["Venue"].unique())
    venue_rows = []
    for i, v in enumerate(all_venues):
        city, country = VENUE_GEO[v]
        sub = master[master["Venue"] == v]
        venue_rows.append({
            "VenueKey": i + 1,
            "VenueName": v,
            "City": city,
            "Country": country,
            "MatchesHostedTotal": int(len(sub)),
            "MatchesWithBBB": int(sub["HasBallByBall"].sum()),
        })
    dim_venue = pd.DataFrame(venue_rows)
    venue_to_key = dim_venue.set_index("VenueName")["VenueKey"].to_dict()

    # 4. dim_player (union of batters, non-strikers, bowlers, players out, and PoM)
    batters = set(df["Batter"].dropna().unique())
    non_strikers = set(df["Non Striker"].dropna().unique())
    bowlers = set(df["Bowler"].dropna().unique())
    poms = set(master["PlayerOfMatch"].dropna().unique())
    all_players = sorted(batters | non_strikers | bowlers | poms)
    dim_player = pd.DataFrame([
        {
            "PlayerKey": i + 1,
            "PlayerName": p,
            "HasBatted": int(p in batters or p in non_strikers),
            "HasBowled": int(p in bowlers),
            "PlayerOfMatchAwards": int((master["PlayerOfMatch"] == p).sum()),
        }
        for i, p in enumerate(all_players)
    ])
    player_to_key = dim_player.set_index("PlayerName")["PlayerKey"].to_dict()

    # 5. dim_match (BI export with surrogate keys + readable labels)
    dim_match = master.copy()
    dim_match["Date"] = dim_match["Date"].dt.strftime("%Y-%m-%d")
    dim_match["VenueKey"] = dim_match["Venue"].map(venue_to_key)
    dim_match["BatFirstKey"] = dim_match["BatFirst"].map(team_to_key)
    dim_match["BatSecondKey"] = dim_match["BatSecond"].map(team_to_key)
    dim_match["WinnerKey"] = dim_match["Winner"].map(team_to_key)  # NaN for No Result
    dim_match["TossWinnerKey"] = dim_match["TossWinner"].map(team_to_key)
    dim_match["PlayerOfMatchKey"] = dim_match["PlayerOfMatch"].map(player_to_key)

    # 6. fact_deliveries (compact, typed, zero redundant strings for Power BI & MySQL)
    df_out = df.copy()
    df_out["Date"] = df_out["Date"].dt.strftime("%Y-%m-%d")
    fact = pd.DataFrame({
        "DeliveryID": np.arange(1, len(df_out) + 1),
        "MatchID": df_out["Match ID"].astype(int),
        "SeasonKey": df_out["Season"].astype(int),
        "VenueKey": df_out["Venue"].map(venue_to_key).astype(int),
        "DeliverySeq": df_out["DeliverySeq"].astype(int),
        "Innings": df_out["Innings"].astype(int),
        "OverNum": df_out["Over"].astype(int),
        "BallNum": df_out["Ball"].astype(int),
        "Phase": df_out["Phase"],
        "BattingTeamKey": np.where(
            df_out["Innings"] == 1,
            df_out["Bat First"].map(team_to_key),
            df_out["Bat Second"].map(team_to_key),
        ).astype(int),
        "BowlingTeamKey": np.where(
            df_out["Innings"] == 1,
            df_out["Bat Second"].map(team_to_key),
            df_out["Bat First"].map(team_to_key),
        ).astype(int),
        "BatterKey": df_out["Batter"].map(player_to_key).astype(int),
        "NonStrikerKey": df_out["Non Striker"].map(player_to_key).astype(int),
        "BowlerKey": df_out["Bowler"].map(player_to_key).astype(int),
        "BatterRuns": df_out["Batter Runs"].astype(int),
        "ExtraRuns": df_out["Extra Runs"].astype(int),
        "RunsFromBall": df_out["Runs From Ball"].astype(int),
        "BowlerRunsConceded": df_out["Bowler Runs Conceded"].astype(int),
        "ExtraType": df_out["ExtraTypeClean"],
        "IsValidBall": df_out["Valid Ball"].astype(int),
        "IsBallRebowled": df_out["Ball Rebowled"].astype(int),
        "IsWide": df_out["IsWide"].astype(int),
        "IsNoBall": df_out["IsNoBall"].astype(int),
        "IsBatterBallFaced": df_out["IsBatterBallFaced"].astype(int),
        "IsFour": df_out["IsFour"].astype(int),
        "IsSix": df_out["IsSix"].astype(int),
        "IsDotBall": df_out["IsDotBall"].astype(int),
        "IsLegalDotBall": df_out["IsLegalDotBall"].astype(int),
        "IsWicket": df_out["Wicket"].astype(int),
        "DismissalMethod": df_out["Method"],
        "PlayerOutKey": df_out["Player Out"].map(player_to_key),  # NaN if no wicket
        "IsBowlerWicket": df_out["IsBowlerWicket"].astype(int),
        "IsNonBowlerWicket": df_out["IsNonBowlerWicket"].astype(int),
        "InningsRunsAfter": df_out["Innings Runs"].astype(int),
        "InningsWicketsAfter": df_out["Innings Wickets"].astype(int),
        "BatterCumRuns": df_out["BatterCumRuns"].astype(int),
        "BatterCumBallsFaced": df_out["BatterCumBallsFaced"].astype(int),
        "TargetScore": df_out["Target Score"].astype(int),
        "IsDLS_Effective": df_out["IsDLS_Effective"].astype(int),
    })

    # ── Write outputs ──────────────────────────────────────────────────────
    df_out.to_csv(PROCESSED_DIR / "ipl_deliveries_clean.csv", index=False)
    master_export = master.copy()
    master_export["Date"] = master_export["Date"].dt.strftime("%Y-%m-%d")
    master_export.to_csv(PROCESSED_DIR / "ipl_matches_master.csv", index=False)

    dim_season.to_csv(BI_DIR / "dim_season.csv", index=False)
    dim_team.to_csv(BI_DIR / "dim_team.csv", index=False)
    dim_venue.to_csv(BI_DIR / "dim_venue.csv", index=False)
    dim_player.to_csv(BI_DIR / "dim_player.csv", index=False)
    dim_match.to_csv(BI_DIR / "dim_match.csv", index=False)
    fact.to_csv(BI_DIR / "fact_deliveries.csv", index=False)

    # ── Reconciliation & post-clean audit ────────────────────────────────────
    audit = {
        "raw": raw_audit,
        "tutorial_bugs_quantified": {
            "chasing_win_pct_delivery_grain_WRONG": deliv_chased_pct,
            "chasing_win_pct_match_grain_CORRECT": match_chased_pct,
            "chasing_win_pct_bias_pp": round(deliv_chased_pct - match_chased_pct, 2),
            "raw_batter_balls_faced_mismatch_rows": raw_bbf_mismatch,
            "player_names_mangled_by_str_title_count": len(sample_mangled),
            "player_names_mangled_examples": sample_mangled[:10],
            "venues_missed_by_tutorial_map": unmapped_venues_check,
            "non_bowler_wickets_count": int(df["IsNonBowlerWicket"].sum()),
            "bowler_wickets_count": int(df["IsBowlerWicket"].sum()),
            "target_score_dls_mismatch_matches": int(master["IsTargetMismatch"].sum()),
        },
        "cleaned": {
            "fact_deliveries_rows": int(len(fact)),
            "dim_match_rows": int(len(dim_match)),
            "dim_match_with_bbb": int(dim_match["HasBallByBall"].sum()),
            "dim_match_metadata_only": int((dim_match["HasBallByBall"] == 0).sum()),
            "dim_match_with_metadata": int(dim_match["HasMetadata"].sum()),
            "dim_match_2023_no_metadata": int((dim_match["HasMetadata"] == 0).sum()),
            "dim_season_rows": int(len(dim_season)),
            "dim_team_rows": int(len(dim_team)),
            "dim_venue_rows": int(len(dim_venue)),
            "dim_player_rows": int(len(dim_player)),
            "total_runs_scored": int(fact["RunsFromBall"].sum()),
            "total_batter_runs": int(fact["BatterRuns"].sum()),
            "total_extra_runs": int(fact["ExtraRuns"].sum()),
            "total_fours": int(fact["IsFour"].sum()),
            "total_sixes": int(fact["IsSix"].sum()),
            "total_wickets": int(fact["IsWicket"].sum()),
            "total_bowler_wickets": int(fact["IsBowlerWicket"].sum()),
            "total_legal_balls": int(fact["IsValidBall"].sum()),
            "total_dot_balls_all": int(fact["IsDotBall"].sum()),
            "total_dot_balls_legal": int(fact["IsLegalDotBall"].sum()),
            "dls_effective_matches": int(dim_match["IsDLS_Effective"].sum()),
            "dls_target_mismatch_ids": master.loc[master["IsTargetMismatch"] == 1, "MatchID"].astype(int).tolist(),
            "reconciliation_checks": {
                "runs_sum_matches_raw": int(fact["RunsFromBall"].sum()) == int(bbb_raw["Runs From Ball"].sum()),
                "batter_plus_extra_equals_total": int(fact["BatterRuns"].sum() + fact["ExtraRuns"].sum()) == int(fact["RunsFromBall"].sum()),
                "bowler_plus_non_bowler_equals_total_wickets": int(fact["IsBowlerWicket"].sum() + fact["IsNonBowlerWicket"].sum()) == int(fact["IsWicket"].sum()),
                "no_orphan_match_keys": bool(fact["MatchID"].isin(dim_match["MatchID"]).all()),
                "no_orphan_venue_keys": bool(fact["VenueKey"].isin(dim_venue["VenueKey"]).all()),
                "no_orphan_team_keys": bool(fact["BattingTeamKey"].isin(dim_team["TeamKey"]).all() and fact["BowlingTeamKey"].isin(dim_team["TeamKey"]).all()),
                "no_orphan_player_keys": bool(fact["BatterKey"].isin(dim_player["PlayerKey"]).all() and fact["BowlerKey"].isin(dim_player["PlayerKey"]).all()),
            },
        },
        "source_coverage_gaps": {
            "missing_2023_metadata_matches": int((master["Season"] == 2023).sum()),
            "missing_2023_match_id_note": "Match 1359519 (LSG vs CSK, 2023-05-03, abandoned due to rain) absent from both raw files.",
            "metadata_only_match_ids": only_meta["MatchID"].astype(int).sort_values().tolist(),
        },
    }

    (PROCESSED_DIR / "data_quality_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


if __name__ == "__main__":
    result = run_pipeline()
    print("=== IPL Cleaning & Star-Schema Pipeline Complete ===")
    print(json.dumps(result["cleaned"], indent=2))
    print("\n=== Tutorial Bugs Quantified ===")
    print(json.dumps(result["tutorial_bugs_quantified"], indent=2))
