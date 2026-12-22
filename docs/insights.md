# Analytical Findings & Cricket Strategy Insights (2008–2023)

All findings below are empirically verified from `outputs/analysis_summary.json`, `sql/*.sql`, and `python/notebooks/01_ipl_eda.ipynb`.

---

## 1. Executive Headline Findings
1. **Chasing holds a statistically significant edge — winning the toss does not.**
   - Across `1,005` decided ball-by-ball matches (`2008–2023`), chasing teams won **`548 / 1,005 = 54.53%`** (95% Wilson CI: `[51.44%, 57.58%]`, `z = 2.871`, **`p = 0.0041`**).
   - Across `946` decided matches with toss metadata (`2008–2022`), the toss winner won **`489 / 946 = 51.69%`** (95% Wilson CI: `[48.51%, 54.86%]`, `z = 1.040`, **`p = 0.298`** — indistinguishable from a 50/50 coin flip).
   - Yet captains' **field-first preference surged `+27.0 pp`**: from **`48.1%`** (`2008–2013`) to **`75.1%`** (`2018–2022`).
2. **Chennai Super Kings & Mumbai Indians dominate IPL championships.**
   - **CSK (`5 titles / 5 runners-up, 10 finals`)** reached the Final in **62.5%** of all 16 IPL editions.
   - **MI (`5 titles / 1 runner-up, 6 finals`)** boasts an **`83.3%` conversion rate** in Finals.
   - Only **KKR (`2`)**, **RR (`1`)**, **SRH (`1`)**, **GT (`1`)**, and **DCH (`1`)** have lifted the trophy.
3. **Batting ceilings jumped sharply in 2016 and 2022–2023.**
   - **Virat Kohli (`973 runs, SR 152.0, 2016`)** remains untouchable as the all-time Orange Cap peak, ahead of **Shubman Gill (`890, 2023`)** and **Jos Buttler (`863, 2022`)**.
   - **David Warner** is the only 3-time Orange Cap winner (`2015, 2017, 2019`); **Chris Gayle** won the Most-Sixes title **4 times** (`2011–2013, 2015`), peaking at **`59` sixes in 2012**.
   - **Yashasvi Jaiswal (`13 balls, 2023`)** broke the all-time fastest-fifty record under MCC-compliant ball counting, ahead of **KL Rahul (`14, 2018`)** and **Pat Cummins (`14, 2022`)**.
4. **Bowlers create pressure through dots — and death overs drive extreme scoring.**
   - **DJ Bravo (`2013`)** and **HV Patel (`2021`)** share the single-season Purple Cap record (`32` bowler-credited wickets). **B Kumar (`2016–2017`)** and **DJ Bravo (`2013, 2015`)** each won twice.
   - **Dale Steyn (`202` legal dot balls, `52.7%` dot rate, `5.44` econ in `2013`)** set the gold standard for dot-ball pressure.
   - Phase breakdown across all `239,693` deliveries:
     - **Powerplay (1–6):** `7.74` RR | **`47.3%` dot balls** | `19.3%` boundaries (`2,855` wkts)
     - **Middle (7–15):** `7.72` RR | `32.4%` dot balls | `13.5%` boundaries (`4,564` wkts)
     - **Death (16–20):** **`9.86` RR** (`+2.14` RR jump!) | `28.6%` dot balls | **`20.0%` boundaries** (`4,408` wkts in just 5 overs!)
5. **All-Time Leaders (2008–2023):**
   - **Runs:** `V Kohli (7,122)` > `S Dhawan (6,573)` > `DA Warner (6,310)` > `RG Sharma (6,165)` > `SK Raina (5,512)`.
   - **Bowler-Credited Wickets:** `YS Chahal (183, econ 7.64)` & `DJ Bravo (183, econ 8.38)` > `PP Chawla (177)` > `A Mishra (170)` > `R Ashwin (169)` & `B Kumar (169)`.
   - **Player of the Match (`2008–2022` metadata):** `AB de Villiers (25)` > `CH Gayle (22)` > `RG Sharma (18)` & `DA Warner (18)` > `MS Dhoni (17)`.

---

## 2. Why Data Cleaning & Grain Discipline Changed Conclusions
- **Chasing Win %:** Counting deliveries (tutorial bug) understated chasing win % by **`-1.15 pp`** (`53.38%` vs. `54.53%`) because dominant chases end in fewer overs.
- **Lowest Target Scores:** Unfiltered `MIN(Target Score)` falsely treats rain-shortened DLS games (`43` in 2014, `48` in 2017, `52` in 2011, `53` in 2008, `54` in 2009, `58` in 2016) as full 20-over batting collapses (true non-DLS lows were `71, 68, 82, 68, 102, 99`).
- **Fastest Fifties:** Fixing the raw CSV's `Batter Balls Faced` bug (which counted wides and skipped no-balls) corrected **55,692 rows** and restored official records (`PJ Cummins` 14 balls instead of 13; `AC Gilchrist` 17 instead of 16; `CH Gayle` 17 instead of 16).
- **Venue Consolidation:** Merging historical renames revealed **Wankhede (`111`)**, **M Chinnaswamy (`87`)**, **Eden Gardens (`86`)**, **Arun Jaitley (`85`)**, and **MA Chidambaram (`76`)** as the top 5 hosts — and pushed **MCA Stadium, Pune (`51`)** into the Top 10!

---

## 3. Team Chasing Win % Caution (Small-Sample Effects)
While **Gujarat Titans (`77.8%, 14/18`)**, **Gujarat Lions (`75.0%, 12/16`)**, and **RPS (`66.7%, 10/15`)** headline raw chasing percentages, their 95% Wilson CIs are wide due to small sample sizes. Among **long-tenured franchises (`n ≥ 100` chases)**:
- **CSK:** `65.0%` (`65/100`) — genuinely elite chasing consistency
- **MI:** `59.5%` (`69/116`)
- **KKR:** `58.9%` (`73/124`)
- **RR:** `56.6%` (`60/106`)
- **RCB:** `52.1%` (`61/117`)
- **PBKS:** `51.4%` (`54/105`)
- **DC:** `48.9%` (`64/131`)

---

## 4. Recommended Next Iterations
1. **Add IPL 2023–2026 match metadata & ball-by-ball files** (e.g., from Cricsheet) to evaluate the Impact Player rule's scoring surge and fill the 2023 toss/PoM gap.
2. **Enrich `dim_player`** with batting hand, bowling style (pace vs. spin), and role to analyze matchup edges (e.g., left-arm pace vs. openers in Powerplay).
3. **Complete Power BI `.pbix`** using `powerbi/dashboard_blueprint.md` and commit screenshots to `screenshots/`.
