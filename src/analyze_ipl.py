"""Core IPL analytics engine & publication-grade chart generator (2008-2023).

Reads processed star-schema exports from data/bi_exports/ and produces:
    - outputs/analysis_summary.json
    - outputs/charts/01_orange_cap_by_season.png ... 10_venues_and_toss_impact.png

Uses only standard library + pandas/numpy/matplotlib/seaborn (no scipy dependency).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parents[1]
BI_DIR = ROOT / "data" / "bi_exports"
PROCESSED_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "outputs"
CHART_DIR = OUT_DIR / "charts"

# Cohesive portfolio palette
NAVY = "#0F172A"
BLUE = "#2563EB"
SKY = "#38BDF8"
ORANGE = "#F97316"
AMBER = "#F59E0B"
PURPLE = "#7C3AED"
TEAL = "#0D9488"
EMERALD = "#10B981"
CRIMSON = "#DC2626"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"
GRID_COL = "#E2E8F0"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "axes.labelsize": 11,
    "axes.labelcolor": "#1E293B",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "font.family": "DejaVu Sans",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.25,
})


def wilson_ci(wins: int, total: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score confidence interval (percentage 0-100)."""
    if total == 0:
        return (0.0, 0.0)
    p = wins / total
    denom = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / denom
    margin = (z * math.sqrt((p * (1 - p) + z**2 / (4 * total)) / total)) / denom
    return (round(max(0.0, center - margin) * 100, 2), round(min(1.0, center + margin) * 100, 2))


def binomial_two_sided_z_pvalue(wins: int, total: int, p0: float = 0.5) -> tuple[float, float]:
    """Two-sided normal-approx z-test vs null proportion p0 (using math.erfc)."""
    if total == 0:
        return (0.0, 1.0)
    p_hat = wins / total
    se = math.sqrt(p0 * (1 - p0) / total)
    z = (p_hat - p0) / se
    pval = math.erfc(abs(z) / math.sqrt(2.0))
    return (round(z, 3), round(pval, 5))


def add_source_footer(fig: plt.Figure, text: str) -> None:
    fig.text(
        0.01, -0.02, text,
        fontsize=8.5, color=SLATE, style="italic", ha="left", va="top",
    )


def style_axes(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID_COL, linestyle="--", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)


def short_name(full_name: str, max_len: int = 16) -> str:
    return full_name if len(full_name) <= max_len else full_name[: max_len - 1] + "…"


def run_analysis() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(BI_DIR / "fact_deliveries.csv")
    dim_match = pd.read_csv(BI_DIR / "dim_match.csv")
    dim_season = pd.read_csv(BI_DIR / "dim_season.csv")
    dim_team = pd.read_csv(BI_DIR / "dim_team.csv")
    dim_venue = pd.read_csv(BI_DIR / "dim_venue.csv")
    dim_player = pd.read_csv(BI_DIR / "dim_player.csv")
    audit = json.loads((PROCESSED_DIR / "data_quality_audit.json").read_text(encoding="utf-8"))

    player_map = dim_player.set_index("PlayerKey")["PlayerName"].to_dict()
    team_map = dim_team.set_index("TeamKey")["TeamName"].to_dict()
    team_code = dim_team.set_index("TeamKey")["ShortCode"].to_dict()

    # Enrich fact with readable names where needed for aggregations
    f = fact.copy()
    f["Batter"] = f["BatterKey"].map(player_map)
    f["Bowler"] = f["BowlerKey"].map(player_map)
    f["BattingTeam"] = f["BattingTeamKey"].map(team_map)
    f["BattingCode"] = f["BattingTeamKey"].map(team_code)
    f["BowlingTeam"] = f["BowlingTeamKey"].map(team_map)
    f["BowlingCode"] = f["BowlingTeamKey"].map(team_code)

    # Matches with ball-by-ball vs metadata
    m_bbb = dim_match[dim_match["HasBallByBall"] == 1].copy()
    m_meta_decided = dim_match[(dim_match["HasMetadata"] == 1) & (dim_match["IsNoResult"] == 0)].copy()

    # ── 1. ORANGE CAP BY SEASON (with Balls Faced, SR, Avg, 4s, 6s) ────────
    bat_season = (
        f.groupby(["SeasonKey", "BatterKey", "Batter"], as_index=False)
        .agg(
            Runs=("BatterRuns", "sum"),
            BallsFaced=("IsBatterBallFaced", "sum"),
            Fours=("IsFour", "sum"),
            Sixes=("IsSix", "sum"),
            Innings=("MatchID", "nunique"),
        )
    )
    dismissals = (
        f[f["PlayerOutKey"].notna()]
        .assign(OutKey=lambda d: d["PlayerOutKey"].astype(int))
        .groupby(["SeasonKey", "OutKey"])
        .size()
        .rename("Outs")
    )
    bat_season = bat_season.merge(
        dismissals, left_on=["SeasonKey", "BatterKey"], right_index=True, how="left"
    )
    bat_season["Outs"] = bat_season["Outs"].fillna(0).astype(int)
    bat_season["StrikeRate"] = np.where(
        bat_season["BallsFaced"] > 0, bat_season["Runs"] * 100 / bat_season["BallsFaced"], 0.0
    ).round(2)
    bat_season["Average"] = np.where(
        bat_season["Outs"] > 0, bat_season["Runs"] / bat_season["Outs"], bat_season["Runs"]
    ).round(2)

    orange_idx = bat_season.groupby("SeasonKey")["Runs"].idxmax()
    orange = bat_season.loc[orange_idx].sort_values("SeasonKey").reset_index(drop=True)
    # Primary team played for in that season
    bat_team = (
        f.groupby(["SeasonKey", "BatterKey", "BattingCode"]).size().reset_index(name="n")
        .sort_values("n", ascending=False).drop_duplicates(["SeasonKey", "BatterKey"])
    )
    orange = orange.merge(bat_team[["SeasonKey", "BatterKey", "BattingCode"]], on=["SeasonKey", "BatterKey"], how="left")

    fig, ax = plt.subplots(figsize=(13.5, 6.8))
    colors_o = [CRIMSON if r == orange["Runs"].max() else ORANGE for r in orange["Runs"]]
    bars = ax.barh(orange["SeasonKey"].astype(str), orange["Runs"], color=colors_o, edgecolor="white", height=0.72)
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    ax.set_xlim(0, orange["Runs"].max() * 1.24)
    ax.set_xlabel("Total Season Runs")
    ax.set_ylabel("Season")
    ax.set_title("IPL Orange Cap Winners by Season (2008–2023)", pad=22, loc="left")
    ax.text(
        0, 1.015,
        "Virat Kohli's 973 runs (2016, SR 152.0) remains the all-time peak  |  Shubman Gill (2023) is #2 with 890 runs",
        transform=ax.transAxes, fontsize=10, color=SLATE,
    )
    for _, row in orange.iterrows():
        y = str(int(row["SeasonKey"]))
        ax.text(14, y, f"{row['Batter']} ({row['BattingCode']})", va="center", ha="left",
                color="white", fontweight="bold", fontsize=9.2)
        ax.text(row["Runs"] + 12, y, f"{int(row['Runs'])} runs  |  SR {row['StrikeRate']:.1f}",
                va="center", ha="left", color=NAVY, fontsize=8.8, fontweight="bold")
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv (2008–2023, 1,005 matches). Strike Rate uses MCC-compliant balls faced (wides excluded, no-balls included).")
    fig.savefig(CHART_DIR / "01_orange_cap_by_season.png")
    plt.close(fig)

    # ── 2. MOST SIXES BY SEASON ────────────────────────────────────────────
    six_idx = bat_season.groupby("SeasonKey")["Sixes"].idxmax()
    most_sixes = (
        bat_season.sort_values(["SeasonKey", "Sixes", "Runs"], ascending=[True, False, False])
        .drop_duplicates("SeasonKey")
        .reset_index(drop=True)
    )
    most_sixes = most_sixes.merge(bat_team[["SeasonKey", "BatterKey", "BattingCode"]], on=["SeasonKey", "BatterKey"], how="left")

    fig, ax = plt.subplots(figsize=(13.5, 6.8))
    colors_s = [CRIMSON if v == most_sixes["Sixes"].max() else BLUE for v in most_sixes["Sixes"]]
    ax.barh(most_sixes["SeasonKey"].astype(str), most_sixes["Sixes"], color=colors_s, edgecolor="white", height=0.72)
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    ax.set_xlim(0, most_sixes["Sixes"].max() * 1.25)
    ax.set_xlabel("Sixes Hit in Season")
    ax.set_ylabel("Season")
    ax.set_title("Most Sixes in Each IPL Season (2008–2023)", pad=22, loc="left")
    ax.text(
        0, 1.015,
        "Chris Gayle led the league in 4 seasons (2011–2013, 2015) and holds the single-season record of 59 sixes (2012)",
        transform=ax.transAxes, fontsize=10, color=SLATE,
    )
    for _, row in most_sixes.iterrows():
        y = str(int(row["SeasonKey"]))
        ax.text(0.8, y, f"{row['Batter']} ({row['BattingCode']})", va="center", ha="left",
                color="white", fontweight="bold", fontsize=9.2)
        ax.text(row["Sixes"] + 0.8, y, f"{int(row['Sixes'])} sixes  ({int(row['Runs'])} runs)",
                va="center", ha="left", color=NAVY, fontsize=8.8, fontweight="bold")
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv (2008–2023). Note: ties broken by higher total season runs.")
    fig.savefig(CHART_DIR / "02_most_sixes_by_season.png")
    plt.close(fig)

    # ── 3. PURPLE CAP BY SEASON (BOWLER-CREDITED WICKETS ONLY) ─────────────
    bowl_season = (
        f.groupby(["SeasonKey", "BowlerKey", "Bowler"], as_index=False)
        .agg(
            Wickets=("IsBowlerWicket", "sum"),
            LegalBalls=("IsValidBall", "sum"),
            RunsConceded=("BowlerRunsConceded", "sum"),
            DotBallsLegal=("IsLegalDotBall", "sum"),
            DotBallsAll=("IsDotBall", "sum"),
            Matches=("MatchID", "nunique"),
        )
    )
    bowl_season["Economy"] = np.where(
        bowl_season["LegalBalls"] > 0, bowl_season["RunsConceded"] * 6 / bowl_season["LegalBalls"], 0.0
    ).round(2)
    bowl_season["DotBallPct"] = np.where(
        bowl_season["LegalBalls"] > 0, bowl_season["DotBallsLegal"] * 100 / bowl_season["LegalBalls"], 0.0
    ).round(1)
    bowl_team = (
        f.groupby(["SeasonKey", "BowlerKey", "BowlingCode"]).size().reset_index(name="n")
        .sort_values("n", ascending=False).drop_duplicates(["SeasonKey", "BowlerKey"])
    )
    # Break wicket ties by better economy (official IPL convention!)
    purple = (
        bowl_season.sort_values(["SeasonKey", "Wickets", "Economy"], ascending=[True, False, True])
        .drop_duplicates("SeasonKey")
        .reset_index(drop=True)
        .merge(bowl_team[["SeasonKey", "BowlerKey", "BowlingCode"]], on=["SeasonKey", "BowlerKey"], how="left")
    )

    fig, ax = plt.subplots(figsize=(13.5, 6.8))
    colors_p = [AMBER if w == purple["Wickets"].max() else PURPLE for w in purple["Wickets"]]
    ax.barh(purple["SeasonKey"].astype(str), purple["Wickets"], color=colors_p, edgecolor="white", height=0.72)
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    ax.set_xlim(0, purple["Wickets"].max() * 1.25)
    ax.set_xlabel("Bowler-Credited Wickets")
    ax.set_ylabel("Season")
    ax.set_title("IPL Purple Cap Winners by Season (2008–2023)", pad=22, loc="left")
    ax.text(
        0, 1.015,
        "Excludes 1,046 non-bowler dismissals (run outs, retired hurt/out, obstructing)  |  DJ Bravo (2013) & H Patel (2021) share record: 32 wkts",
        transform=ax.transAxes, fontsize=9.8, color=SLATE,
    )
    for _, row in purple.iterrows():
        y = str(int(row["SeasonKey"]))
        txt_col = NAVY if row["Wickets"] == purple["Wickets"].max() else "white"
        ax.text(0.5, y, f"{row['Bowler']} ({row['BowlingCode']})", va="center", ha="left",
                color=txt_col, fontweight="bold", fontsize=9.2)
        ax.text(row["Wickets"] + 0.5, y, f"{int(row['Wickets'])} wkts  |  Econ {row['Economy']:.2f}",
                va="center", ha="left", color=NAVY, fontsize=8.8, fontweight="bold")
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv (2008–2023). Official bowler wickets: caught, bowled, lbw, c&b, stumped, hit wicket. Ties broken by economy rate.")
    fig.savefig(CHART_DIR / "03_purple_cap_by_season.png")
    plt.close(fig)

    # ── 4. MOST LEGAL DOT BALLS BY SEASON ──────────────────────────────────
    dots = (
        bowl_season.sort_values(["SeasonKey", "DotBallsLegal", "Economy"], ascending=[True, False, True])
        .drop_duplicates("SeasonKey")
        .reset_index(drop=True)
        .merge(bowl_team[["SeasonKey", "BowlerKey", "BowlingCode"]], on=["SeasonKey", "BowlerKey"], how="left")
    )

    fig, ax = plt.subplots(figsize=(13.5, 6.8))
    colors_d = [AMBER if v == dots["DotBallsLegal"].max() else TEAL for v in dots["DotBallsLegal"]]
    ax.barh(dots["SeasonKey"].astype(str), dots["DotBallsLegal"], color=colors_d, edgecolor="white", height=0.72)
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    ax.set_xlim(0, dots["DotBallsLegal"].max() * 1.25)
    ax.set_xlabel("Legal Dot Balls Bowled (0 Runs From Ball)")
    ax.set_ylabel("Season")
    ax.set_title("Most Legal Dot Balls Bowled per IPL Season (2008–2023)", pad=22, loc="left")
    ax.text(
        0, 1.015,
        "DW Steyn (2013) holds the peak with 202 legal dot balls (52.7%)  |  New-ball specialists dominate pressure creation",
        transform=ax.transAxes, fontsize=10, color=SLATE,
    )
    for _, row in dots.iterrows():
        y = str(int(row["SeasonKey"]))
        txt_col = NAVY if row["DotBallsLegal"] == dots["DotBallsLegal"].max() else "white"
        ax.text(3.0, y, f"{row['Bowler']} ({row['BowlingCode']})", va="center", ha="left",
                color=txt_col, fontweight="bold", fontsize=9.2)
        ax.text(row["DotBallsLegal"] + 3.0, y, f"{int(row['DotBallsLegal'])} dots  ({row['DotBallPct']:.1f}% of legal balls)",
                va="center", ha="left", color=NAVY, fontsize=8.7, fontweight="bold")
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv (2008–2023). Legal dot ball = Valid Ball == 1 AND Runs From Ball == 0.")
    fig.savefig(CHART_DIR / "04_most_dot_balls_by_season.png")
    plt.close(fig)

    # ── 5. HIGHEST & LOWEST TARGETS (FLAGGING DLS-REVISED MATCHES!) ────────
    hi_target = m_bbb.groupby("Season")["TargetScore"].max().reset_index(name="HighestTarget")
    lo_all = m_bbb.groupby("Season")["TargetScore"].min().reset_index(name="LowestTarget_All")
    lo_norm = (
        m_bbb[m_bbb["IsDLS_Effective"] == 0]
        .groupby("Season")["TargetScore"]
        .min()
        .reset_index(name="LowestTarget_NonDLS")
    )
    targets = hi_target.merge(lo_all, on="Season").merge(lo_norm, on="Season")
    targets["HasDLS_Lowest"] = targets["LowestTarget_All"] < targets["LowestTarget_NonDLS"]

    fig, axes = plt.subplots(2, 1, figsize=(13.5, 8.2), sharex=True)
    ax1, ax2 = axes
    ax1.plot(targets["Season"], targets["HighestTarget"], marker="o", color=CRIMSON, linewidth=2.5, markersize=7)
    ax1.fill_between(targets["Season"], targets["HighestTarget"], 190, color=CRIMSON, alpha=0.07)
    for _, r in targets.iterrows():
        y_off = -9 if int(r["HighestTarget"]) in (212, 223, 231, 232) else 4.2
        ax1.text(r["Season"], r["HighestTarget"] + y_off, f"{int(r['HighestTarget'])}", ha="center",
                 va="bottom" if y_off > 0 else "top", fontsize=8.8, fontweight="bold", color=NAVY)
    ax1.set_ylim(192, 280)
    ax1.set_ylabel("Runs")
    ax1.set_title("Highest & Lowest Target Scores per Season — Why DLS Filtering Matters", pad=22, loc="left")
    ax1.text(0, 1.035, "Top: Highest target set each season (peak: 264 in 2013, RCB vs PW; 258 in 2023, LSG vs PBKS)",
             transform=ax1.transAxes, fontsize=9.8, color=SLATE)
    style_axes(ax1)

    ax2.plot(targets["Season"], targets["LowestTarget_NonDLS"], marker="o", color=TEAL, linewidth=2.5,
             markersize=7, label="Lowest Target (Full / Non-DLS Matches)")
    ax2.plot(targets["Season"], targets["LowestTarget_All"], marker="s", color=AMBER, linewidth=1.8,
             linestyle="--", markersize=6, label="Lowest Target (All Matches, incl. DLS-Revised)")
    dls_pts = targets[targets["HasDLS_Lowest"]]
    for _, r in dls_pts.iterrows():
        ax2.annotate(
            f"DLS: {int(r['LowestTarget_All'])}",
            xy=(r["Season"], r["LowestTarget_All"]),
            xytext=(r["Season"], r["LowestTarget_All"] - 14),
            ha="center", fontsize=8, color="#B45309", fontweight="bold",
            arrowprops=dict(arrowstyle="->", color="#B45309", lw=0.8),
        )
    for _, r in targets.iterrows():
        if int(r["Season"]) == 2023:
            offset = 6
        elif r["HasDLS_Lowest"]:
            offset = 6
        else:
            offset = -11
        ax2.text(r["Season"], r["LowestTarget_NonDLS"] + offset, f"{int(r['LowestTarget_NonDLS'])}",
                 ha="center", fontsize=8.5, fontweight="bold", color=TEAL)
    ax2.set_ylim(20, 160)
    ax2.set_xticks(targets["Season"])
    ax2.set_ylabel("Runs")
    ax2.set_xlabel("Season")
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID_COL)
    style_axes(ax2)
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv + ipl-matches.csv (2008–2023). 21 matches have Target Score ≠ Innings 1 Runs + 1 (DLS / rain-revised targets).")
    fig.savefig(CHART_DIR / "05_targets_highest_lowest_dls.png")
    plt.close(fig)

    # ── 6. IPL TITLES WON & FINAL APPEARANCES ──────────────────────────────
    finals = dim_match[dim_match["IsFinal"] == 1].sort_values("Season").copy()
    finals["RunnerUp"] = np.where(finals["Winner"] == finals["BatFirst"], finals["BatSecond"], finals["BatFirst"])

    title_counts = finals["Winner"].value_counts().rename("Titles")
    ru_counts = finals["RunnerUp"].value_counts().rename("RunnersUp")
    final_tbl = pd.concat([title_counts, ru_counts], axis=1).fillna(0).astype(int)
    final_tbl["Finals"] = final_tbl["Titles"] + final_tbl["RunnersUp"]
    final_tbl["WinPctInFinals"] = (final_tbl["Titles"] * 100 / final_tbl["Finals"]).round(1)
    final_tbl = final_tbl.sort_values(["Titles", "Finals", "RunnersUp"], ascending=[False, False, False]).reset_index()
    final_tbl.columns = ["Team", "Titles", "RunnersUp", "Finals", "WinPctInFinals"]

    fig, ax = plt.subplots(figsize=(12.5, 6.2))
    y_pos = np.arange(len(final_tbl))
    ax.barh(y_pos, final_tbl["Titles"], color=AMBER, edgecolor="white", height=0.68, label="IPL Titles Won")
    ax.barh(y_pos, final_tbl["RunnersUp"], left=final_tbl["Titles"], color="#94A3B8", edgecolor="white",
            height=0.68, label="Runners-Up (Final Lost)")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(final_tbl["Team"], fontsize=10, fontweight="bold")
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    ax.set_xlim(0, final_tbl["Finals"].max() + 2.2)
    ax.set_xlabel("Finals Played")
    ax.set_title("IPL Championships & Final Appearances by Franchise (2008–2023)", pad=22, loc="left")
    ax.text(
        0, 1.02,
        "CSK and MI lead with 5 titles each across 16 seasons  |  CSK reached 10 finals (62.5% of all IPL seasons)",
        transform=ax.transAxes, fontsize=10, color=SLATE,
    )
    for i, r in final_tbl.iterrows():
        f_word = "final" if r["Finals"] == 1 else "finals"
        label = f"{r['Titles']}W / {r['RunnersUp']}RU  ({r['Finals']} {f_word})"
        ax.text(r["Finals"] + 0.18, i, label, va="center", ha="left", fontsize=9.2, color=NAVY, fontweight="bold")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID_COL)
    add_source_footer(fig, "Source: dim_match.csv (16 verified IPL Finals, 2008–2023). Rebrands merged (DC/DD, PBKS/KXIP, RPS); DCH kept separate from SRH.")
    fig.savefig(CHART_DIR / "06_ipl_titles_and_finals.png")
    plt.close(fig)

    # ── 7. CHASING VS DEFENDING WIN % BY SEASON (MATCH-GRAIN + BUG PROOF!) ─
    chase_season = (
        m_bbb.groupby("Season")["ChasedSuccessfully"]
        .agg(ChasingWins="sum", TotalMatches="count")
        .reset_index()
    )
    chase_season["ChasingWins"] = chase_season["ChasingWins"].astype(int)
    chase_season["DefendingWins"] = chase_season["TotalMatches"] - chase_season["ChasingWins"]
    chase_season["ChasingPct"] = (chase_season["ChasingWins"] * 100 / chase_season["TotalMatches"]).round(1)
    chase_season["DefendingPct"] = (chase_season["DefendingWins"] * 100 / chase_season["TotalMatches"]).round(1)

    overall_chase_wins = int(m_bbb["ChasedSuccessfully"].sum())
    overall_bbb_matches = int(len(m_bbb))
    overall_chase_pct = round(overall_chase_wins * 100 / overall_bbb_matches, 2)
    z_chase, p_chase = binomial_two_sided_z_pvalue(overall_chase_wins, overall_bbb_matches, 0.5)
    ci_chase_lo, ci_chase_hi = wilson_ci(overall_chase_wins, overall_bbb_matches)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 6.2), gridspec_kw={"width_ratios": [3.2, 1.15]})
    x = np.arange(len(chase_season))
    w = 0.39
    ax1.bar(x - w / 2, chase_season["ChasingPct"], width=w, color=BLUE, label="Chasing Wins (Bat 2nd)")
    ax1.bar(x + w / 2, chase_season["DefendingPct"], width=w, color=ORANGE, label="Defending Wins (Bat 1st)")
    ax1.axhline(50, color=NAVY, linestyle="--", linewidth=1.1, alpha=0.7, label="50% Parity Line")
    ax1.set_xticks(x)
    ax1.set_xticklabels(chase_season["Season"].astype(str), rotation=45, ha="right", fontsize=9)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_ylim(0, 82)
    ax1.set_ylabel("Share of Decided Matches")
    ax1.set_title("Chasing vs. Defending Win % by Season (Match-Grain)", pad=18, loc="left")
    ax1.text(0, 1.02, f"Overall (n={overall_bbb_matches}): Chasing {overall_chase_pct:.2f}% (95% CI: {ci_chase_lo:.1f}–{ci_chase_hi:.1f}%, z={z_chase}, p={p_chase:.4f})",
             transform=ax1.transAxes, fontsize=9.6, color=SLATE)
    style_axes(ax1)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=GRID_COL, fontsize=9)

    # Right panel: Tutorial Bug vs Corrected Grain!
    bug_vals = [
        audit["tutorial_bugs_quantified"]["chasing_win_pct_delivery_grain_WRONG"],
        audit["tutorial_bugs_quantified"]["chasing_win_pct_match_grain_CORRECT"],
    ]
    b_bars = ax2.bar(["Tutorial Bug\n(Delivery Grain)", "Corrected\n(Match Grain)"], bug_vals,
                     color=[CRIMSON, EMERALD], width=0.58, edgecolor="white")
    ax2.axhline(50, color=NAVY, linestyle="--", linewidth=1.0, alpha=0.6)
    ax2.set_ylim(0, 74)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_title("Why Grain Matters", pad=18, loc="left", fontsize=12.5)
    style_axes(ax2)
    for bar, val in zip(b_bars, bug_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 1.5, f"{val:.2f}%", ha="center",
                 fontweight="bold", fontsize=10.5, color=NAVY)
    diff_pp = audit["tutorial_bugs_quantified"]["chasing_win_pct_bias_pp"]
    ax2.text(0.5, 0.87, f"Bias corrected: {diff_pp:+.2f} pp\n(short chases skew delivery counts)",
             transform=ax2.transAxes, ha="center", va="center", fontsize=8.5, color="#334155",
             bbox=dict(boxstyle="round,pad=0.35", facecolor=LIGHT_BG, edgecolor="#CBD5E1"))
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv (1,005 matches, 2008–2023). Excludes 14 Super Over ties and 4 No-Result matches (not present in BBB).")
    fig.savefig(CHART_DIR / "07_chasing_vs_defending_by_season.png")
    plt.close(fig)

    # ── 8. CHASING WIN % BY TEAM (WITH 95% WILSON CI) ──────────────────────
    team_chase = (
        m_bbb.groupby("BatSecond")["ChasedSuccessfully"]
        .agg(ChasedWins="sum", MatchesChased="count")
        .reset_index()
        .rename(columns={"BatSecond": "Team"})
    )
    team_chase["ChasedWins"] = team_chase["ChasedWins"].astype(int)
    team_chase["ChasingWinPct"] = (team_chase["ChasedWins"] * 100 / team_chase["MatchesChased"]).round(2)
    cis = [wilson_ci(int(r["ChasedWins"]), int(r["MatchesChased"])) for _, r in team_chase.iterrows()]
    team_chase["CI_Low"] = [c[0] for c in cis]
    team_chase["CI_High"] = [c[1] for c in cis]
    team_status = dim_team.set_index("TeamName")["Status"].to_dict()
    team_chase["Status"] = team_chase["Team"].map(team_status)
    team_chase = team_chase.sort_values("ChasingWinPct", ascending=False).reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(13.0, 7.0))
    y_pos = np.arange(len(team_chase))
    bar_cols = [BLUE if st == "Active" else "#94A3B8" for st in team_chase["Status"]]
    xerr_low = team_chase["ChasingWinPct"] - team_chase["CI_Low"]
    xerr_high = team_chase["CI_High"] - team_chase["ChasingWinPct"]
    ax.barh(y_pos, team_chase["ChasingWinPct"], color=bar_cols, edgecolor="white", height=0.68)
    ax.errorbar(team_chase["ChasingWinPct"], y_pos, xerr=[xerr_low, xerr_high],
                fmt="none", ecolor=NAVY, elinewidth=1.2, capsize=3, alpha=0.65)
    ax.axvline(overall_chase_pct, color=CRIMSON, linestyle="--", linewidth=1.3, label=f"IPL Avg ({overall_chase_pct:.1f}%)")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(team_chase["Team"], fontsize=9.8, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_xlabel("Chasing Win % (with 95% Wilson Confidence Interval)")
    ax.set_title("Team Win Percentage While Chasing (2008–2023)", pad=22, loc="left")
    ax.text(0, 1.015, "Blue = Active franchises  |  Grey = Defunct franchises  |  Error bars reflect sample-size uncertainty (note small n for GT/GL/KTK)",
            transform=ax.transAxes, fontsize=9.4, color=SLATE)
    for i, r in team_chase.iterrows():
        ax.text(r["CI_High"] + 1.2, i, f"{r['ChasingWinPct']:.1f}%  ({r['ChasedWins']}/{r['MatchesChased']})",
                va="center", ha="left", fontsize=8.6, color=NAVY, fontweight="bold")
    style_axes(ax, grid_axis="x")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID_COL)
    add_source_footer(fig, "Source: dim_match.csv (1,005 ball-by-ball matches). Rebrands merged (DC/DD, PBKS/KXIP, RPS); DCH kept separate from SRH.")
    fig.savefig(CHART_DIR / "08_chasing_win_pct_by_team.png")
    plt.close(fig)

    # ── 9. FASTEST FIFTY BY SEASON (MCC-COMPLIANT BALLS FACED) ─────────────
    f50 = f[f["BatterCumRuns"] >= 50].copy()
    # Compare raw buggy Batter Balls Faced vs MCC-compliant BatterCumBallsFaced
    raw_bbb = pd.read_csv(ROOT / "data" / "raw" / "ball_by_ball_ipl.csv", usecols=["Batter Balls Faced"])
    raw_f50_vals = raw_bbb["Batter Balls Faced"].values
    f50["RawBatterBallsFaced"] = raw_f50_vals[f50.index]

    fastest_idx = (
        f50.sort_values(["SeasonKey", "BatterCumBallsFaced", "BatterCumRuns"], ascending=[True, True, False])
        .drop_duplicates("SeasonKey")
        .reset_index(drop=True)
    )

    fig, ax = plt.subplots(figsize=(13.5, 6.8))
    colors_f = [CRIMSON if b == fastest_idx["BatterCumBallsFaced"].min() else ORANGE for b in fastest_idx["BatterCumBallsFaced"]]
    ax.barh(fastest_idx["SeasonKey"].astype(str), fastest_idx["BatterCumBallsFaced"],
            color=colors_f, edgecolor="white", height=0.72, label="MCC-Compliant Balls Faced")
    ax.invert_yaxis()
    style_axes(ax, grid_axis="x")
    ax.set_xlim(0, fastest_idx["BatterCumBallsFaced"].max() + 7)
    ax.set_xlabel("Balls Taken to Reach 50 (Wides Excluded, No-Balls Included)")
    ax.set_ylabel("Season")
    ax.set_title("Fastest Fifty in Each IPL Season — MCC-Compliant Count (2008–2023)", pad=22, loc="left")
    ax.text(
        0, 1.015,
        "Yashasvi Jaiswal (13 balls, 2023) broke the all-time record  |  Hollow markers show buggy raw CSV 'Batter Balls Faced' where it differed",
        transform=ax.transAxes, fontsize=9.6, color=SLATE,
    )
    plotted_marker_legend = False
    for _, row in fastest_idx.iterrows():
        y = str(int(row["SeasonKey"]))
        ax.text(0.5, y, f"{row['Batter']} ({row['BattingCode']})", va="center", ha="left",
                color="white", fontweight="bold", fontsize=9.2)
        mcc_b = int(row["BatterCumBallsFaced"])
        raw_b = int(row["RawBatterBallsFaced"])
        suffix = f" (raw CSV: {raw_b})" if raw_b != mcc_b else ""
        ax.text(max(mcc_b, raw_b) + 0.5, y, f"{mcc_b} balls{suffix}",
                va="center", ha="left", color=NAVY, fontsize=8.6, fontweight="bold")
        if raw_b != mcc_b:
            ax.scatter([raw_b], [y], facecolors="none", edgecolors=NAVY, s=65, linewidths=1.8, zorder=5,
                       label="Buggy raw CSV count" if not plotted_marker_legend else None)
            plotted_marker_legend = True
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID_COL, fontsize=9)
    add_source_footer(fig, "Source: ball_by_ball_ipl.csv (2008–2023). Fixes raw column bug that counted wides and skipped no-balls (8,002+ affected 50+ rows).")
    fig.savefig(CHART_DIR / "09_fastest_fifty_by_season.png")
    plt.close(fig)

    # ── 10. TOP VENUES + TOSS DECISION & MATCH IMPACT (2008-2022) ──────────
    top_venues = (
        dim_venue.sort_values("MatchesHostedTotal", ascending=False)
        .head(10)
        .copy()
    )
    # Toss impact (2008-2022 only — metadata available)
    toss_yearly = (
        m_meta_decided.groupby("Season")
        .agg(
            Total=("MatchID", "count"),
            FieldFirst=("TossDecision", lambda s: int((s == "field").sum())),
            TossWins=("TossWonMatch", lambda s: int(s.sum())),
        )
        .reset_index()
    )
    toss_yearly["FieldPct"] = (toss_yearly["FieldFirst"] * 100 / toss_yearly["Total"]).round(1)
    toss_yearly["TossWinPct"] = (toss_yearly["TossWins"] * 100 / toss_yearly["Total"]).round(1)

    toss_wins_tot = int(m_meta_decided["TossWonMatch"].sum())
    toss_n_tot = int(len(m_meta_decided))
    toss_z, toss_p = binomial_two_sided_z_pvalue(toss_wins_tot, toss_n_tot, 0.5)
    toss_ci_lo, toss_ci_hi = wilson_ci(toss_wins_tot, toss_n_tot)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 6.4), gridspec_kw={"width_ratios": [1.35, 1.35]})
    venue_short = {
        "Rajiv Gandhi International Stadium": "Rajiv Gandhi Intl. Stadium",
        "Punjab Cricket Association IS Bindra Stadium": "PCA IS Bindra Stadium",
        "Maharashtra Cricket Association Stadium": "MCA Stadium (Pune)",
        "Dubai International Cricket Stadium": "Dubai Intl. Cricket Stadium",
    }
    ax1.barh(top_venues["VenueName"].replace(venue_short),
             top_venues["MatchesHostedTotal"], color=TEAL, edgecolor="white", height=0.68)
    ax1.invert_yaxis()
    style_axes(ax1, grid_axis="x")
    ax1.set_xlim(0, top_venues["MatchesHostedTotal"].max() + 20)
    ax1.set_xlabel("Matches Hosted (Canonical Venue)")
    ax1.set_title("Top 10 Most-Hosted IPL Venues (2008–2023)", pad=18, loc="left", fontsize=12.5)
    for i, (_, r) in enumerate(top_venues.iterrows()):
        ax1.text(r["MatchesHostedTotal"] + 1.5, i, f"{int(r['MatchesHostedTotal'])} ({r['City']})",
                 va="center", ha="left", fontsize=8.8, color=NAVY, fontweight="bold")

    ax2.plot(toss_yearly["Season"], toss_yearly["FieldPct"], marker="o", color=BLUE, linewidth=2.3,
             label="Chose to Field First (%)")
    ax2.plot(toss_yearly["Season"], toss_yearly["TossWinPct"], marker="s", color=AMBER, linewidth=2.1,
             label="Toss Winner Also Won Match (%)")
    ax2.axhline(50, color=NAVY, linestyle="--", linewidth=1.0, alpha=0.6)
    ax2.set_ylim(20, 96)
    ax2.set_xticks(toss_yearly["Season"][::2])
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_xlabel("Season (Metadata: 2008–2022)")
    ax2.set_ylabel("Percentage of Decided Matches")
    ax2.set_title("Toss Strategy Shift vs. Toss Advantage", pad=18, loc="left", fontsize=12.5)
    ax2.text(0, 1.02, f"Overall Toss-Win Match Rate: {toss_wins_tot/toss_n_tot*100:.1f}% (n={toss_n_tot}, p={toss_p:.3f})",
             transform=ax2.transAxes, fontsize=9.2, color=SLATE)
    style_axes(ax2)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID_COL, fontsize=8.8)
    add_source_footer(fig, "Source: dim_venue.csv & dim_match.csv. Venues include 18 SO/NR matches. Toss metadata covers 2008–2022 only (2023 absent in ipl-matches.csv).")
    fig.savefig(CHART_DIR / "10_venues_and_toss_impact.png")
    plt.close(fig)

    # ── EXTRA BONUS TABLES FOR SUMMARY JSON (Player of Match, Top All-Time, Phase, DLS) ──
    alltime_bat = (
        f.groupby(["BatterKey", "Batter"], as_index=False)
        .agg(Runs=("BatterRuns", "sum"), Balls=("IsBatterBallFaced", "sum"),
             Fours=("IsFour", "sum"), Sixes=("IsSix", "sum"), Matches=("MatchID", "nunique"))
        .sort_values("Runs", ascending=False).head(10)
    )
    alltime_bat["StrikeRate"] = (alltime_bat["Runs"] * 100 / alltime_bat["Balls"]).round(2)

    alltime_bowl = (
        f.groupby(["BowlerKey", "Bowler"], as_index=False)
        .agg(Wickets=("IsBowlerWicket", "sum"), LegalBalls=("IsValidBall", "sum"),
             RunsConceded=("BowlerRunsConceded", "sum"), DotBalls=("IsLegalDotBall", "sum"),
             Matches=("MatchID", "nunique"))
        .sort_values("Wickets", ascending=False).head(10)
    )
    alltime_bowl["Economy"] = (alltime_bowl["RunsConceded"] * 6 / alltime_bowl["LegalBalls"]).round(2)

    pom_top10 = (
        dim_match[dim_match["PlayerOfMatch"].notna()]["PlayerOfMatch"]
        .value_counts().head(10).reset_index()
    )
    pom_top10.columns = ["Player", "Awards"]

    phase_summary = (
        f.groupby("Phase", as_index=False)
        .agg(
            Deliveries=("DeliveryID", "count"),
            LegalBalls=("IsValidBall", "sum"),
            Runs=("RunsFromBall", "sum"),
            Wickets=("IsWicket", "sum"),
            Fours=("IsFour", "sum"),
            Sixes=("IsSix", "sum"),
            DotBalls=("IsLegalDotBall", "sum"),
        )
    )
    phase_summary["RunRate"] = (phase_summary["Runs"] * 6 / phase_summary["LegalBalls"]).round(2)
    phase_summary["DotPct"] = (phase_summary["DotBalls"] * 100 / phase_summary["LegalBalls"]).round(1)
    phase_summary["BoundaryPct"] = ((phase_summary["Fours"] + phase_summary["Sixes"]) * 100 / phase_summary["LegalBalls"]).round(1)
    phase_order = {"Powerplay (1-6)": 1, "Middle (7-15)": 2, "Death (16-20)": 3}
    phase_summary = phase_summary.sort_values("Phase", key=lambda s: s.map(phase_order))

    summary: dict[str, Any] = {
        "headline_kpis": {
            "seasons_covered": "2008–2023 (16 seasons)",
            "total_matches_master": int(len(dim_match)),
            "matches_with_ball_by_ball": int(len(m_bbb)),
            "matches_metadata_only": int((dim_match["HasBallByBall"] == 0).sum()),
            "matches_with_metadata_2008_2022": int(dim_match["HasMetadata"].sum()),
            "total_deliveries": int(len(f)),
            "total_runs": int(f["RunsFromBall"].sum()),
            "total_fours": int(f["IsFour"].sum()),
            "total_sixes": int(f["IsSix"].sum()),
            "total_wickets_all": int(f["IsWicket"].sum()),
            "total_bowler_wickets": int(f["IsBowlerWicket"].sum()),
            "total_non_bowler_wickets": int(f["IsNonBowlerWicket"].sum()),
            "total_legal_dots": int(f["IsLegalDotBall"].sum()),
            "canonical_teams": int(len(dim_team)),
            "canonical_venues": int(len(dim_venue)),
            "unique_players": int(len(dim_player)),
            "dls_effective_matches": int(dim_match["IsDLS_Effective"].sum()),
            "super_over_matches": int(dim_match["IsSuperOver"].sum()),
            "no_result_matches": int(dim_match["IsNoResult"].sum()),
        },
        "statistical_tests": {
            "chasing_win_pct_match_grain": {
                "wins": overall_chase_wins,
                "total": overall_bbb_matches,
                "pct": overall_chase_pct,
                "wilson_95_ci": [ci_chase_lo, ci_chase_hi],
                "z_vs_50pct": z_chase,
                "p_value": p_chase,
                "significant_at_0_05": p_chase < 0.05,
            },
            "toss_winner_match_win_pct_2008_2022": {
                "wins": toss_wins_tot,
                "total": toss_n_tot,
                "pct": round(toss_wins_tot * 100 / toss_n_tot, 2),
                "wilson_95_ci": [toss_ci_lo, toss_ci_hi],
                "z_vs_50pct": toss_z,
                "p_value": toss_p,
                "significant_at_0_05": toss_p < 0.05,
            },
            "field_first_decision_rate_2008_2022": {
                "early_era_2008_2013_pct": round(float(m_meta_decided[m_meta_decided["Season"] <= 2013]["TossDecision"].eq("field").mean() * 100), 1),
                "late_era_2018_2022_pct": round(float(m_meta_decided[m_meta_decided["Season"] >= 2018]["TossDecision"].eq("field").mean() * 100), 1),
            },
        },
        "orange_cap": orange[["SeasonKey", "Batter", "BattingCode", "Runs", "BallsFaced", "StrikeRate", "Average", "Fours", "Sixes"]].to_dict("records"),
        "most_sixes": most_sixes[["SeasonKey", "Batter", "BattingCode", "Sixes", "Runs"]].to_dict("records"),
        "purple_cap": purple[["SeasonKey", "Bowler", "BowlingCode", "Wickets", "Economy", "RunsConceded", "LegalBalls"]].to_dict("records"),
        "most_dot_balls": dots[["SeasonKey", "Bowler", "BowlingCode", "DotBallsLegal", "DotBallPct", "Economy"]].to_dict("records"),
        "targets_by_season": targets.to_dict("records"),
        "titles_and_finals": final_tbl.to_dict("records"),
        "chasing_by_season": chase_season.to_dict("records"),
        "chasing_by_team": team_chase.to_dict("records"),
        "fastest_fifty": fastest_idx[["SeasonKey", "MatchID", "Batter", "BattingCode", "BatterCumBallsFaced", "RawBatterBallsFaced", "BatterCumRuns"]].to_dict("records"),
        "top_10_venues": top_venues[["VenueName", "City", "Country", "MatchesHostedTotal", "MatchesWithBBB"]].to_dict("records"),
        "toss_by_season_2008_2022": toss_yearly.to_dict("records"),
        "alltime_top10_batters": alltime_bat.to_dict("records"),
        "alltime_top10_bowlers": alltime_bowl.to_dict("records"),
        "top10_player_of_match_2008_2022": pom_top10.to_dict("records"),
        "phase_summary": phase_summary.to_dict("records"),
        "charts_generated": sorted(p.name for p in CHART_DIR.glob("*.png")),
    }

    (OUT_DIR / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    s = run_analysis()
    print("=== IPL Analysis & Charts Complete ===")
    print("Charts generated:", len(s["charts_generated"]), s["charts_generated"])
    print("\nHeadline KPIs:", json.dumps(s["headline_kpis"], indent=2))
    print("\nStatistical Tests:", json.dumps(s["statistical_tests"], indent=2))
