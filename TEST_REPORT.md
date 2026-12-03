# Verification report

Run on Windows on 3 December 2026.

Offline follow-up. Opened the standalone HTML directly from disk in Edge and verified player search, season selection, side-by-side comparison, phase charts, CSV download, and the import logbook. The rebuilt site also passed the Pages subpath and data integrity check.

Squad and finance update. The six Python unit tests and four JavaScript model tests passed. The build reconciled 1,243 matches and all 4,163 player-season export rows. The retention check independently reconciled 184 players, 55 overseas players and ₹295.60 crore in published purses across ten teams. Name matching linked 175 retained players to the current IPL data snapshot. The nine without linked profiles remain on the roster. Edge tests passed both from disk and over local HTTP, covering franchise selection, manual roster changes, bid ceilings, franchise DCF, player inferences, comparison, export and mobile layout. The financial tests use synthetic input assumptions.

| Check | Result |
| --- | --- |
| Python unit suite | 6 passed. Covers extras, legal balls versus balls faced, boundaries, run-outs, retirements, unknown dismissal types, run accounting, super-over exclusion, null rates, phase boundaries, stable aliases, duplicates, and auction validation/privacy |
| Frontend syntax | `node --check site/app.js` passed |
| Official data ingestion | 1,243 accepted matches, 809 player profiles, zero import warnings, errors, duplicate matches, or rejected matches |
| Source-to-storage reconciliation | 295,732 delivery records, 401,738 recorded delivery runs and 175 super-over deliveries matched. Zero innings mismatches |
| People Register | 19,027 canonical rows and 7,559 additional name rows accepted |
| Built artifact smoke test | Relative paths resolved from a subpath. All 809 profiles and 4,163 career/season CSV rows checked. Phase counts summed to overall counts for all player periods |
| Edge/Chromium smoke test | Alias search, historical profiles, comparison, role switching, shared phase scale, logbook, CSV, no-results handling, missing snapshot and 360 px layout checked |
| GitHub-hosted workflow and deployment | Pending execution in the user's GitHub repository |

The archive covers 18 April 2008 through 31 May 2026. SHA-256 for the IPL archive is `46ff2f5e41147510a55502e52ea8761b216a319974cad907d6ff2d8c2d4be495`. Register checksums and UTC run times are in the built logbook.

The browser checked 973 runs for Virat Kohli and 687 for AB de Villiers in 2016, and 28 wickets for Mohammed Shami in 2023. [RCB’s Kohli season recap](https://royalchallengers.com/rcb-cricket-news/news/the-season-of-virat-kohli-ipl-2016), [RCB’s de Villiers season table](https://royalchallengers.com/rcb-cricket-news/around-the-world/ab-de-villiers-was-definitely-in-line-for-t20i-return-quinton-de), [2023 season wicket leaders](https://www.ipl.com/series/indian-premier-league-2023-127579/overview).

Auction arithmetic and rejected inputs were exercised with isolated test fixtures. The shipped real-data snapshot includes no auction prices. The test suite does not establish per-innings parity against an independent scorecard database, validate advanced models, or cover every device and assistive technology.

To repeat the browser smoke test, start the dashboard locally and run `node tests/browser.cjs` with Playwright available. Set `CCR_URL` for a different preview URL or `CCR_BROWSER` to use an installed Chromium executable.
