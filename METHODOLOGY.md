# Methodology and model status

## Scope and identity

CCR imports the official Cricsheet IPL JSON archive and People Register. The match registry resolves every player reference to a stable Cricsheet ID. The People Register supplies canonical unique names and aliases for search. Name similarity never determines identity. Player matches count covered appearances listed by Cricsheet or observed in delivery records. That measure can include appearances with no batting or bowling opportunity.

Super overs are kept for reconciliation and excluded from regulation performance. Shortened matches contribute the deliveries actually recorded. Phase windows are based on absolute over number, using overs 1–6, 7–15, and 16 onward. These windows can differ from official powerplay allocations in reduced-overs matches. DLS target changes carry no synthetic runs or balls into player records.

## Scoring

| Metric | Calculation |
| --- | --- |
| Batter runs | Runs credited off the bat |
| Balls faced | Recorded deliveries to the striker excluding wides, including no-balls, following the linear scoring convention |
| Dismissals | Player recorded out, including non-striker run-outs and retired out. Retired hurt and retired not out are excluded |
| Batting average | Batter runs per dismissal |
| Batting strike rate | Batter runs per 100 balls faced |
| Boundary rate | Scored fours and sixes per 100 balls faced. All-run or overthrow events marked as non-boundaries are excluded |
| Legal balls | Deliveries excluding wides and no-balls |
| Runs conceded | Runs off the bat plus wide and no-ball extras. Byes, leg byes, and penalty runs are excluded |
| Bowler wickets | Bowled, caught, caught and bowled, lbw, stumped, and hit wicket |
| Bowling economy | Runs conceded per six legal balls |
| Bowling average | Runs conceded per bowler wicket |
| Bowling strike rate | Legal balls per bowler wicket |

Rates use pooled counts, round to two decimals, and are null with a zero denominator. Player outputs can differ from providers that use a different balls-faced convention. A dismissal in a phase contributes to the dismissed player's phase, even when that player was at the non-striker's end. Distinct wicket records on one delivery are retained. Phase meters show volumes on a shared maximum when comparing two players.

[NSW Cricket Umpires’ and Scorers’ Association scorers’ manual](https://nswcusa.cricketnsw.com.au/app/uploads/2020/05/Scorers-Manual-130922-w-sheets.pdf#page=47).

## Form baseline

For each player and role, sort their performance matches by date and numeric match ID. Start weighted volume and exposure at zero. For each observed match, update each as 0.25 × current contribution + 0.75 × prior weighted contribution. A match with no relevant numerator or denominator leaves that role’s state untouched. Divide weighted volume by weighted exposure and scale to batting strike rate or bowling economy. Seasons restart the baseline from zero. The result describes observed performance. CCR has no time decay for calendar gaps, uncertainty intervals, minimum sample threshold, or calibrated predictive claim.

## Auction capital efficiency

Price is the recorded input in whole INR. Runs per crore equals covered season batter runs × 10,000,000 ÷ price. Wickets per crore uses covered season bowler wickets. The denominator is a sale price; the numerator pools covered season output across all teams. The reported auction team comes from the CSV and is neither matched to player stints nor used to calculate performance. Missed matches and missing source matches can change observed totals. Missing covered appearances produce null efficiency and a warning. Input source links are checked for HTTP(S) format. Their contents, price accuracy, and team assignments require human verification.

## Reconciliation and limitations

Delivery runs are verified against batting runs plus itemised extras. SQLite delivery counts, recorded runs, and super-over deliveries are tied to accepted JSON. Every inning’s stored deliveries and team runs reconcile after adding its inning-level penalty runs. The archive has coverage limits. Reconciliation verifies the transformation of the supplied archive, and scorecard spot checks test selected external reference points. No attempt is made to impute absent matches, diagnose injuries, or infer defensive contributions from batting and bowling statistics.

The public build requires zero import errors. Unknown required fields, unresolved identities, duplicate match IDs, unsupported extras or dismissals, malformed records and reconciliation discrepancies appear in the log. Warnings remain visible. Each build uses the original file bytes to calculate SHA-256 checksums. Concurrent local builds should use one process at a time because the local logbook and SQLite output are shared.

## Research roadmap

The tools below implement the initial squad coverage and valuation scenarios. The future work in the table refers to calibrated models and source-based estimates.

| Area | Status and next evidence |
| --- | --- |
| Player profiles, phase outputs, EWMA, auction CSV | Implemented descriptive MVP |
| Contextual ability | Future. Define opposition, venue, innings state and role baselines. Evaluate with season-forward splits |
| Comeback regimes, ageing and exceptional longevity | Future. Track selection and censoring, estimate persistent changes, and test robustness for small samples |
| Availability and cross-league adjustment | Future. Source independent availability data and estimate league transfer from overlapping players with uncertainty |
| Sporting valuation and auction price | Future. Estimate role-specific replacement impact and carry uncertainty. Model reported auction prices independently |
| One- and three-season forecasts | Future. Backtest against simple baselines with walk-forward splits and report error and interval coverage |
| Squad synergy and FFI | Future. Define FFI, version its inputs, account for lineup exposure and uncertainty, and test predictive value |
| Elo, calibrated probabilities, Monte Carlo | Future. Benchmark temporal out-of-sample probabilities, check calibration, then simulate with verified competition rules |
| Auction optimisation | Future. Define roster, overseas, budget and availability constraints and compare solver decisions with benchmark strategies |
| Franchise business valuation | Future. Build an independent financial model from appropriately sourced franchise revenue, cash flow and capital inputs |
| Research reports and daily player reels | Future. Generate editable outputs from validated snapshots with source, date and sample size |

## 2027 pre-auction squad analysis

The roster baseline comes from the IPL retention advisory of 18 November 2026. Purse and slot figures use the 25 November auction register advisory, including Mumbai Indians’ updated ₹30.25 crore. The baseline covers 184 players, 55 overseas players, 66 open places, 25 overseas openings and ₹295.60 crore of remaining purse across ten franchises. No final auction list is assumed. [Retention advisory](https://www.iplt20.com/news/article/tata-ipl-2027-player-retentions-announced) · [Purse update](https://www.iplt20.com/news/article/1-220-players-feature-on-auction-register-for-tata-ipl-2027-player-auction)

Names link by stable ID, a curated alias crosswalk, or a unique normalized Register alias. Unmatched players stay on the roster. Historical phase benchmarks pool the league’s balls and runs over the selected season or seasons. Squad screens start with the two latest covered seasons. Exposure thresholds are 60 batting balls or 36 legal bowling balls per phase. A phase with at least two eligible players at or above the benchmark provides observed depth. One indicates dependence on a single supported option. None triggers an auction priority when samples exist, or an evidence gap when samples are too small. The rates capture scoring pace and economy. Dismissal risk, wickets, venue, opponent, batting order, spin versus pace, role scarcity, current fitness, and squad fit require additional research. A player can appear in multiple phases.

## Auction bid ceiling

First compare historical rates in the selected phase and at the same user-entered annual balls. Divide a batting strike-rate difference by 100 or a bowling economy improvement by six to estimate incremental runs per ball. Multiply by annual balls, assumed availability and the user's crore-per-run amount. Discount that benefit at period-end for one to three seasons. The candidate value equals the alternative's present-value cost plus the incremental benefit. The bid ceiling is limited to the unreserved purse and goes to zero when a required roster slot is unavailable. The asking price is treated as an upfront cost. This simple comparison holds the assumed workload and rate difference constant. Team budget usage, contract cash timing, and candidate eligibility beyond the retained lists should be verified separately.

## Franchise DCF

Discount annual free cash flow to the firm and the terminal value at the user’s cost of capital. Terminal value equals next year's free cash flow divided by the cost of capital less terminal growth. Equity value equals operating enterprise value less net debt, assuming no additional non-operating adjustments. The result uses user assumptions and no supplied franchise cash-flow estimates. [Damodaran’s FCFF valuation framework](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/lectures/fcff.html)

