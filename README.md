# Cricket Capital Research

A local-first IPL research dashboard for comparing players by season, batting and bowling phase, recent form, and sourced auction capital efficiency. Python transforms official Cricsheet inputs into SQLite and a static GitHub Pages site. The viewer loads individual profiles as needed and needs no account, database server, paid service, or JavaScript build step.

## Run on Windows

If you already have the built **Cricket-Capital-Research.html**, double-click it and open it in Edge or Chrome. It includes the player data, CSV export and logbook and works without a server. The source ZIP contains the build files. To build a fresh offline dashboard from source, use the first two commands below and open the HTML file inside `dist`.

Install Python 3.11 or newer, with Python on PATH. Open PowerShell in this repository and run:

```powershell
python fetch_sources.py
python ccr.py
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [the local dashboard](http://127.0.0.1:8000/) while PowerShell is running. Press Ctrl+C to stop it. If Windows recognises `py` instead of `python`, substitute `py` in those commands. The setup uses no pip packages. The workflow on GitHub installs Python for you.

A normal rerun reuses the downloaded inputs. Run `python fetch_sources.py --refresh` before rebuilding to pull a fresh snapshot. Keep local copies of the raw inputs if you want to reproduce a specific run. Their identifiers are the SHA-256 checksums in the logbook.

## Research workflow

Start at **2027 squads & auction needs**. Select a franchise to see the retained roster, purse, open slots, overseas slots, and observed batting and bowling depth by phase. Use the squad editor to test roster changes. The dashboard saves edits in the browser when available. **Use official snapshot** restores the published baseline for that team.

Open a linked player for a phase inference and sample-size notes. In **Auction finance**, compare a candidate and alternative in the same phase. Use your own workload, value per run, fee, availability and reserve assumptions. The separate **Franchise business valuation** calculator accepts your own free cash-flow projections, cost of capital, terminal growth and net debt.

Search by Register name, alias, or Cricsheet ID. Select a player, a season, and Batting or Bowling. Compare with a second player on the same phase scale. Inspect the latest ten recorded performance matches for the selected period and export the full player-season table as CSV. Use the logbook for provenance and validation.

The build prints the path to `local/import-log.json` on completion or validation failure. A failed import exits nonzero and retains the prior dashboard manifest. Successful imports update `local/ipl.sqlite` and `dist/`. The dashboard displays the logbook for its own snapshot.

## Auction workflow

Create a CSV under `local/` with these headers. Use matching Cricsheet IDs and season labels from the dashboard.

```csv
player_id,season,team,price_inr,source_url
```

Enter sold price in whole Indian rupees, a source URL per row, and at most one sale per player and season. Check the underlying source and redistribution rights before using the data. Build with:

```powershell
python ccr.py --auctions local/auctions.csv
```

Results go to `local/auction-results.json`. To include sourced auction rows in a locally served dashboard, add `--publish-auctions`. The supplied Pages workflow builds only from Cricsheet, with no auction input. Treat all files in a dashboard produced with the auction flag as public-capable, including old version folders. Never upload your local `dist/` as a substitute for the clean Pages build.

## Checks

```powershell
python -m unittest discover -s tests -v
python verify_build.py
```

If Node.js is installed, `node --check site/app.js` also checks the frontend syntax. [Test report](TEST_REPORT.md).

## Publish to GitHub Pages

1. Create your GitHub repository. Commit the contents of this folder, including the hidden `.github` and `.gitignore` files. Keep local inputs, databases, private research code, and generated output out of the public repository.
2. In **Settings → Pages → Build and deployment**, select **GitHub Actions**.
3. Under **Actions**, choose **Publish CCR to GitHub Pages** and run it from the default branch. Review the build log before sharing the deployed link.
4. For updates, rerun the same workflow. It fetches the official sources, runs the checks, and publishes the newly built static artifact. The separate verification workflow runs on pushes and pull requests without deploying.

[GitHub Pages configuration](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Research references

- [Methodology, limitations, and model roadmap](METHODOLOGY.md)
- [Data dictionary](DATA_DICTIONARY.md)
- [Cricsheet downloads](https://cricsheet.org/downloads/), [JSON schema](https://cricsheet.org/format/json/), [People Register](https://cricsheet.org/register/) and [licensing](https://cricsheet.org/licensing/)

Contains Cricsheet match and People Register data, transformed by CCR, under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). Archive notices are included in each published snapshot. CCR is an independent research project.

