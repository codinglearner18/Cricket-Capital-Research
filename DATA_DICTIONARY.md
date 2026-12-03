# Data dictionary

## Inputs

| Source | Identity and content |
| --- | --- |
| IPL ZIP | Numeric filename stem is the match ID. The JSON supplies season and dates, match registry, rosters, innings, deliveries, extras and dismissals |
| People Register | `people.csv` maps `identifier` to `name` and `unique_name`. `names.csv` maps the same ID to additional names |
| Auction CSV | `player_id`, `season`, `team`, `price_inr` (positive integer rupees), `source_url` (HTTP(S)). Player ID and season form the unique key |
| 2027 retentions | Official franchise, player name, overseas flag and dated retention and purse sources. The curated crosswalk maps display names to Cricsheet IDs |

## SQLite in local/ipl.sqlite

| Table | Grain | Main fields |
| --- | --- | --- |
| matches | One match | `match_id`, `season` (source text), `date` (first source date, ISO form) |
| appearances | One match and player | `match_id`, `player` (Register ID) |
| innings | One match and innings | `team`, `super_over`, `penalty_runs`, `source_runs`, `source_deliveries` |
| deliveries | One recorded ball within match, innings and zero-based over | `delivery` (one-based sequence within over, including illegal balls), `phase`, `super_over`, batter and bowler Register IDs, runs and countable flags |
| dismissals | One credited dismissal by player and kind within a delivery | Keys identify the delivery, plus `phase`, `super_over`, `player`, `kind` |

## Published paths under dist/data

| File | Grain and fields |
| --- | --- |
| manifest.json | Schema version, input and transformation version, relative path, player/match counts, seasons, date coverage, build UTC, attribution, auction flag |
| v1/&lt;version&gt;/index.json | Search list of Register IDs with unique names and aliases |
| v1/&lt;version&gt;/players/&lt;id&gt;.json | Player identity, periods, phase metrics, recent match rows, EWMA and any explicitly published auction rows |
| v1/&lt;version&gt;/players.csv | One player and season or career row, with volume and rate columns, covered matches and source attribution |
| v1/&lt;version&gt;/logbook.json | Snapshot validation and public provenance |
| v1/&lt;version&gt;/benchmarks.json | League-wide phase totals for each covered season and career, with runs, balls faced, runs conceded and legal balls |
| v1/&lt;version&gt;/source-notices.txt | Attribution, license and notices preserved from the match archive |

`periods.All` is the career view. Season labels retain their source representation. Counts are integers. Core fields `runs`, `faced`, `outs`, `conceded`, `legal`, `wickets`, and `boundaries` follow the scoring definitions. Rates `bat_average`, `strike_rate`, `boundary_rate`, `economy`, `bowl_average`, and `bowl_strike_rate` have two-decimal precision or are null (blank in CSV). `form` includes an EWMA rate and observation count. Auction efficiency fields are `runs_per_crore` and `wickets_per_crore`.

## Logbook

UTC timestamps mark start and finish. Each source entry records the provider URL, filename, SHA-256, and byte count. Register and auction counters track rows, accepted rows, duplicate rows, rejected rows and missing mandatory fields. Match counters track ZIP members, JSON members, accepted matches, duplicate IDs, rejected files, missing keys encountered and non-JSON members. A fatal match error rejects the whole match and captures its first encountered error. Atomic match inserts prevent partial rows.

`source_totals` reports accepted JSON delivery counts and runs before regulation filtering. `reconciliation` records stored counts, inning penalty totals, inning mismatches and a pass flag. `warnings` and `errors` include source locations. The local logbook includes auction validation details when supplied. The public logbook omits private auction input details.

