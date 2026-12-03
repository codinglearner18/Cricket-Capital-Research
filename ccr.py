"""Cricket Capital Research offline builder (Python 3.11+, standard library)."""
import argparse
import csv
import hashlib
import io
import json
import re
import sqlite3
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from shutil import copytree
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
LICENSE = "https://opendatacommons.org/licenses/by/1-0/"
CREDIT = "Contains Cricsheet match and People Register data, transformed by CCR, under ODC-BY 1.0."
IPL = "https://cricsheet.org/downloads/ipl_json.zip"
PEOPLE = "https://cricsheet.org/register/people.csv"
NAMES = "https://cricsheet.org/register/names.csv"
BOWLER = {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}
OTHER_OUT = {"run out", "retired out", "obstructing the field", "timed out", "hit the ball twice", "handled the ball"}
NOT_OUT = {"retired hurt", "retired not out"}
EXTRAS = {"wides", "noballs", "byes", "legbyes", "penalty"}
PHASES = ("Powerplay window", "Middle", "Death")
FIELDS = ("runs", "faced", "outs", "conceded", "legal", "wickets", "boundaries")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value):
    require(type(value) is int and value >= 0, f"Expected a nonnegative integer, got {value!r}")
    return value


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_file(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


def write_offline_dashboard(site, manifest, index, players, audit, data):
    read_json = lambda path: json.loads(path.read_text(encoding="utf-8"))
    snapshot = {"manifest": manifest, "index": index, "profiles": {p["id"]: p for p in players},
                "audit": audit, "retentions": read_json(site / "retentions.json"),
                "benchmarks": read_json(data / "benchmarks.json"),
                "files": {name: (data / name).read_text(encoding="utf-8")
                                        for name in ("players.csv", "source-notices.txt")}}
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    html = (site / "index.html").read_text(encoding="utf-8")
    for name in ("style.css", "planning.css"):
        html = html.replace(f'<link rel="stylesheet" href="{name}">',
                            "<style>\n" + (site / name).read_text(encoding="utf-8") + "\n</style>")
    scripts = ['<script type="application/json" id="offline-snapshot">' + payload + "</script>\n"]
    for name in ("analysis.js", "squads.js", "app.js"):
        html = html.replace(f'<script defer src="{name}"></script>', "")
        scripts.append("<script>\n" + (site / name).read_text(encoding="utf-8") + "\n</script>\n")
    html = html.replace("</body>", "".join(scripts) + "</body>")
    (site / "Cricket-Capital-Research.html").write_text(html, encoding="utf-8")


def league_phase_benchmarks(players):
    totals = defaultdict(lambda: {phase: Counter() for phase in PHASES})
    for player in players:
        for period, stats in player["periods"].items():
            for phase, counts in stats["phases"].items():
                totals[period][phase].update({key: counts[key] for key in ("runs", "faced", "conceded", "legal")})
    return totals


def audit_retentions(path, identities, log):
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    teams = snapshot["teams"]
    players = [player for team in teams for player in team["players"]]
    require(len(teams) == len({team["id"] for team in teams}) == 10, "Expected ten distinct franchises")
    require(len(players) == len({p["name"] for p in players}) == 184, "Expected 184 unique retentions")
    require(sum(p["overseas"] for p in players) == 55, "Overseas retentions did not reconcile")
    require(sum(round(t["purse"] * 100) for t in teams) == 29560, "Auction purses did not reconcile")
    for team in teams:
        require(len(team["players"]) == team["count"]
                and sum(p["overseas"] for p in team["players"]) == team["overseas"],
                f"{team['id']} roster counts did not reconcile")
    require(set(snapshot["identityCrosswalk"].values()) <= identities.keys(), "Unknown crosswalk identity")
    log["sources"]["retentions"] = {"file": path.name, "url": snapshot["source"], "sha256": sha(path),
                                  "bytes": path.stat().st_size, "as_of": snapshot["asOf"],
                                  "purse_source": snapshot["purseSource"], "purse_as_of": snapshot["purseAsOf"],
                                  "counts": {"teams": len(teams), "players": len(players), "overseas": 55,
                                             "purse_crore": 295.60}}


def issue(log, level, where, message):
    log[level].append({"where": where, "message": str(message)})


def read_register(people, names, log):
    identities, aliases = {}, defaultdict(set)
    for path, canonical in ((people, True), (names, False)):
        csv_log = log["sources"]["people" if canonical else "names"]
        counts = csv_log["counts"] = dict.fromkeys(("rows", "accepted", "duplicates", "rejected", "missing_fields"), 0)
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.DictReader(stream)
            required = {"identifier", "name"} | ({"unique_name"} if canonical else set())
            require(required <= set(rows.fieldnames or []), f"{path.name}: missing Register headers")
            for row in rows:
                counts["rows"] += 1
                missing = sorted(key for key in required if not row.get(key))
                where = f"{path.name}:{rows.line_num}"
                if missing:
                    counts["missing_fields"] += len(missing)
                    counts["rejected"] += 1
                    issue(log, "errors", where, f"Missing fields: {', '.join(missing)}")
                    continue
                person, name = row["identifier"], row["name"]
                if canonical:
                    if person in identities:
                        counts["duplicates"] += 1
                        issue(log, "errors", where, f"Repeated canonical ID {person}")
                        continue
                    identities[person] = row["unique_name"]
                    aliases[person].update((name, row["unique_name"]))
                else:
                    if person not in identities:
                        counts["rejected"] += 1
                        issue(log, "errors", where, f"Unknown Register ID {person}")
                        continue
                    if name in aliases[person]:
                        counts["duplicates"] += 1
                        issue(log, "warnings", where, f"Repeated name {name} for {person}")
                        continue
                    aliases[person].add(name)
                counts["accepted"] += 1
    return identities, aliases


def parse_match(doc, match_id, identities, aliases):
    info = doc["info"]
    require(doc["meta"]["data_version"].split(".")[0] == "1", "Unsupported JSON format version")
    require(info["event"]["name"] == "Indian Premier League" and info["match_type"] == "T20"
            and info["balls_per_over"] == 6, "Expected IPL T20 with six balls per over")
    season = str(info["season"])
    date = min(datetime.fromisoformat(x).date().isoformat() for x in info["dates"])
    registry = info["registry"]["people"]
    roster = set()

    def identity(name):
        person = registry[name]
        require(person in identities, f"Unresolved Register identity: {name} ({person})")
        aliases[person].add(name)
        roster.add(person)
        return person

    for names in info["players"].values():
        for name in names:
            identity(name)

    rows = []
    teams = []
    source = Counter()
    for inning_number, inning in enumerate(doc["innings"], 1):
        super_over = int(bool(inning.get("super_over")))
        penalties = sum(integer(value) for value in inning.get("penalty_runs", {}).values())
        total = penalties
        count = 0
        for over in inning.get("overs", []):
            number = integer(over["over"])
            phase = PHASES[0 if number < 6 else 1 if number < 15 else 2]
            for ball_number, ball in enumerate(over["deliveries"], 1):
                batter = identity(ball["batter"])
                identity(ball["non_striker"])
                bowler = identity(ball["bowler"])
                runs = ball["runs"]
                bat_runs = integer(runs["batter"])
                extras = ball.get("extras", {})
                require(set(extras) <= EXTRAS, f"Unknown extra types: {set(extras) - EXTRAS}")
                extra_runs = sum(integer(value) for value in extras.values())
                recorded_runs = integer(runs["total"])
                require(extra_runs == integer(runs["extras"]) and bat_runs + extra_runs == recorded_runs,
                        f"Run mismatch in innings {inning_number}, over {number}, delivery {ball_number}")
                wide = bool(extras.get("wides"))
                no_ball = bool(extras.get("noballs"))
                require(not (wide and no_ball), "Delivery marked wide and no-ball")
                dismissals = []
                wickets = 0
                for wicket in ball.get("wickets", []):
                    kind = wicket["kind"]
                    require(kind in BOWLER | OTHER_OUT | NOT_OUT, f"Unknown dismissal kind {kind}")
                    player = identity(wicket["player_out"])
                    if kind not in NOT_OUT:
                        dismissals.append((match_id, inning_number, number, ball_number, phase, super_over, player, kind))
                    wickets += kind in BOWLER
                rows.append((match_id, inning_number, number, ball_number, phase, super_over, batter, bowler,
                             bat_runs, int(not wide), int(not (wide or no_ball)), recorded_runs,
                             bat_runs + extras.get("wides", 0) + extras.get("noballs", 0), wickets,
                             int(bat_runs in (4, 6) and not runs.get("non_boundary")), dismissals))
                source["deliveries"] += 1
                source["runs"] += recorded_runs
                source["super_deliveries"] += super_over
                count += 1
                total += recorded_runs
        teams.append((match_id, inning_number, inning["team"], super_over, penalties, total, count))
    return (match_id, season, date), roster, rows, teams, source


SCHEMA = """
CREATE TABLE matches (match_id TEXT PRIMARY KEY, season TEXT, date TEXT);
CREATE TABLE appearances (match_id TEXT, player TEXT, PRIMARY KEY(match_id, player));
CREATE TABLE innings (match_id TEXT, innings INT, team TEXT, super_over INT, penalty_runs INT,
    source_runs INT, source_deliveries INT, PRIMARY KEY(match_id, innings));
CREATE TABLE deliveries (match_id TEXT, innings INT, over_no INT, delivery INT, phase TEXT,
    super_over INT, batter TEXT, bowler TEXT, runs INT, faced INT, legal INT, total INT,
    conceded INT, wickets INT, boundaries INT, PRIMARY KEY(match_id, innings, over_no, delivery));
CREATE TABLE dismissals (match_id TEXT, innings INT, over_no INT, delivery INT, phase TEXT,
    super_over INT, player TEXT, kind TEXT, PRIMARY KEY(match_id, innings, over_no, delivery, player, kind));
"""


def ingest(db, archive, identities, aliases, log):
    db.executescript(SCHEMA)
    counts = log["matches"] = dict.fromkeys(("archive_rows", "json_members", "accepted", "duplicates",
                                            "rejected", "missing_fields", "non_json"), 0)
    totals = Counter()
    seen = set()
    notices = []
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            counts["archive_rows"] += 1
            filename = Path(member.filename).name
            if not filename.endswith(".json"):
                counts["non_json"] += 1
                if filename.upper().startswith(("README", "LICENSE", "COPYING")) and not member.is_dir():
                    notices.append(f"--- {filename} ---\n" + bundle.read(member).decode("utf-8", errors="replace"))
                continue
            counts["json_members"] += 1
            match_id = Path(filename).stem
            if match_id in seen:
                counts["duplicates"] += 1
                issue(log, "errors", member.filename, f"Duplicate match ID {match_id}")
                continue
            seen.add(match_id)
            try:
                require(match_id.isdigit(), "Expected numeric Cricsheet match ID")
                match, roster, rows, innings, source = parse_match(
                    json.loads(bundle.read(member)), match_id, identities, aliases)
                with db:
                    db.execute("INSERT INTO matches VALUES (?,?,?)", match)
                    db.executemany("INSERT INTO appearances VALUES (?,?)", ((match_id, person) for person in roster))
                    db.executemany("INSERT INTO innings VALUES (?,?,?,?,?,?,?)", innings)
                    db.executemany("INSERT INTO deliveries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                   (row[:-1] for row in rows))
                    db.executemany("INSERT INTO dismissals VALUES (?,?,?,?,?,?,?,?)",
                                   (wicket for row in rows for wicket in row[-1]))
                counts["accepted"] += 1
                totals.update(source)
            except (ValueError, TypeError, KeyError, AttributeError, sqlite3.IntegrityError) as exc:
                counts["rejected"] += 1
                counts["missing_fields"] += isinstance(exc, KeyError)
                issue(log, "errors", member.filename, f"{type(exc).__name__}: {exc}")
    log["source_totals"] = dict(totals)
    delivery_count, total_runs, super_count = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(total),0), COALESCE(SUM(super_over),0) FROM deliveries").fetchone()
    mismatches = db.execute("""
        WITH grouped AS (SELECT match_id, innings, COUNT(*) AS balls, SUM(total) AS runs
            FROM deliveries GROUP BY match_id, innings)
        SELECT i.match_id, i.innings FROM innings i LEFT JOIN grouped g USING(match_id, innings)
        WHERE COALESCE(g.balls,0) != i.source_deliveries
           OR COALESCE(g.runs,0) + i.penalty_runs != i.source_runs
    """).fetchall()
    reconciled = (delivery_count, total_runs, super_count) == (
        totals["deliveries"], totals["runs"], totals["super_deliveries"]) and not mismatches
    log["reconciliation"] = {"delivery_rows": delivery_count, "delivery_runs": total_runs,
                             "super_over_delivery_rows": super_count, "inning_mismatches": mismatches,
                             "inning_penalty_runs": db.execute("SELECT COALESCE(SUM(penalty_runs),0) FROM innings").fetchone()[0],
                             "passed": reconciled}
    require(reconciled and counts["accepted"] > 0, "Reconciliation failed or no matches accepted")
    return notices


def ratio(numerator, denominator, scale=1):
    return round(numerator * scale / denominator, 2) if denominator else None


def metrics(values):
    runs, faced, outs, conceded, legal, wickets, boundaries = values
    return dict(zip(FIELDS, values)) | {
        "bat_average": ratio(runs, outs), "strike_rate": ratio(runs, faced, 100),
        "economy": ratio(conceded, legal, 6), "bowl_average": ratio(conceded, wickets),
        "bowl_strike_rate": ratio(legal, wickets), "boundary_rate": ratio(boundaries, faced, 100),
    }


def ewma(events, numerator, denominator, scale):
    weighted_n = weighted_d = 0
    observations = 0
    for row in events:
        if row[numerator] or row[denominator]:
            weighted_n = .25 * row[numerator] + .75 * weighted_n
            weighted_d = .25 * row[denominator] + .75 * weighted_d
            observations += 1
    return {"value": ratio(weighted_n, weighted_d, scale), "observations": observations}


def profiles(db, identities, aliases):
    divisions = defaultdict(lambda: [0] * len(FIELDS))
    events = defaultdict(list)
    query = """
        WITH a AS (
          SELECT match_id, phase, batter player, SUM(runs) runs, SUM(faced) faced,
                 0 outs, 0 conceded, 0 legal, 0 wickets, SUM(boundaries) boundaries
          FROM deliveries WHERE super_over=0 GROUP BY match_id, phase, batter
          UNION ALL
          SELECT match_id, phase, bowler, 0, 0, 0, SUM(conceded), SUM(legal), SUM(wickets), 0
          FROM deliveries WHERE super_over=0 GROUP BY match_id, phase, bowler
          UNION ALL
          SELECT match_id, phase, player, 0, 0, COUNT(*), 0, 0, 0, 0
          FROM dismissals WHERE super_over=0 GROUP BY match_id, phase, player
        )
        SELECT player, season, date, match_id, phase, SUM(runs), SUM(faced), SUM(outs),
               SUM(conceded), SUM(legal), SUM(wickets), SUM(boundaries)
        FROM a JOIN matches USING(match_id) GROUP BY player, match_id, phase
        ORDER BY player, date, CAST(match_id AS INTEGER), phase
    """
    match_lines = {}
    for person, season, date, match_id, phase, *values in db.execute(query):
        line = match_lines.setdefault((person, match_id), (season, date, [0] * len(FIELDS)))[2]
        for index, value in enumerate(values):
            line[index] += value
            for period in ("All", season):
                divisions[person, period, phase][index] += value
                divisions[person, period, "Overall"][index] += value
    for (person, match_id), (season, date, values) in match_lines.items():
        events[person].append({"match_id": match_id, "date": date, "season": season, **metrics(values)})
    appearances = defaultdict(Counter)
    for person, season, count in db.execute(
            "SELECT player, season, COUNT(*) FROM appearances JOIN matches USING(match_id) GROUP BY player, season"):
        appearances[person][season] = count
    result = []
    for person in sorted(appearances, key=lambda key: (identities[key].casefold(), key)):
        periods = {}
        for period in ("All", *sorted(appearances[person], reverse=True)):
            recent = [row for row in events[person] if period == "All" or row["season"] == period]
            periods[period] = {
                **metrics(divisions[person, period, "Overall"]),
                "matches": sum(appearances[person].values()) if period == "All" else appearances[person][period],
                "phases": {phase: metrics(divisions[person, period, phase]) for phase in PHASES},
                "form": {"strike_rate": ewma(recent, "runs", "faced", 100),
                         "economy": ewma(recent, "conceded", "legal", 6)},
            }
        for period, stats in periods.items():
            stats["recent"] = [row for row in events[person]
                               if period == "All" or row["season"] == period][-10:]
        result.append({"id": person, "name": identities[person], "aliases": sorted(aliases[person]),
                       "periods": periods, "auctions": []})
    return result


def import_auction(path, players, log, publish):
    counts = log["sources"]["auction"]["counts"] = dict.fromkeys(
        ("rows", "accepted", "duplicates", "rejected", "missing_fields"), 0)
    lookup = {player["id"]: player for player in players}
    keys = set()
    accepted = []
    fields = {"player_id", "season", "team", "price_inr", "source_url"}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        require(fields <= set(rows.fieldnames or []), f"Auction CSV requires {', '.join(sorted(fields))}")
        for row in rows:
            counts["rows"] += 1
            where = f"{path.name}:{rows.line_num}"
            missing = [key for key in fields if not (row.get(key) or "").strip()]
            if missing:
                counts["missing_fields"] += len(missing)
                counts["rejected"] += 1
                issue(log, "errors", where, f"Missing fields: {', '.join(sorted(missing))}")
                continue
            try:
                person, season, team, source = (row[key].strip() for key in ("player_id", "season", "team", "source_url"))
                amount = Decimal(row["price_inr"].strip())
                require(amount.is_finite() and amount > 0 and amount == amount.to_integral_value() and amount < 10**15,
                        "Price must be a positive whole INR amount below 10^15")
                source_url = urlparse(source)
                require(source_url.scheme in {"https", "http"} and source_url.hostname, "Source needs an HTTP(S) URL")
                require(person in lookup, f"Unknown IPL player ID {person}")
                require(re.fullmatch(r"\d{4}(?:/\d{2,4})?", season), "Invalid season label")
                key = (person, season)
                if key in keys:
                    counts["duplicates"] += 1
                    issue(log, "errors", where, "Repeated player and season")
                    continue
                keys.add(key)
                player = lookup[person]
                season_stats = player["periods"].get(season)
                entry = {"season": season, "team": team, "price_inr": int(amount), "source_url": source,
                         "runs_per_crore": None, "wickets_per_crore": None}
                if season_stats:
                    entry["runs_per_crore"] = ratio(season_stats["runs"], int(amount), 10_000_000)
                    entry["wickets_per_crore"] = ratio(season_stats["wickets"], int(amount), 10_000_000)
                else:
                    issue(log, "warnings", where, "No covered appearances in the supplied season")
                if publish:
                    player["auctions"].append(entry)
                accepted.append({"player_id": person, **entry})
                counts["accepted"] += 1
            except (ValueError, InvalidOperation) as exc:
                counts["rejected"] += 1
                issue(log, "errors", where, exc)
    return accepted


def build(args):
    local, output = ROOT / "local", Path(args.output).resolve()
    require(output != ROOT and ROOT not in output.parents or output == ROOT / "dist",
            "Use the default dist folder or a dedicated output folder outside the repository")
    local.mkdir(exist_ok=True)
    log = {"schema_version": 1, "started_utc": datetime.now(timezone.utc).isoformat(),
           "sources": {}, "warnings": [], "errors": [], "status": "failed"}
    log_path = local / "import-log.json"
    with tempfile.TemporaryDirectory(dir=local) as scratch:
        scratch = Path(scratch)
        db_path = scratch / "ipl.sqlite"
        try:
            paths = {"matches": (Path(args.matches), IPL), "people": (Path(args.people), PEOPLE),
                     "names": (Path(args.names), NAMES)}
            if args.auctions:
                paths["auction"] = (Path(args.auctions), "User-supplied file; source URL required per row")
            for key, (path, source) in paths.items():
                log["sources"][key] = {"file": path.name, "url": source, "sha256": sha(path), "bytes": path.stat().st_size}
            identities, aliases = read_register(paths["people"][0], paths["names"][0], log)
            db = sqlite3.connect(db_path)
            auction_rows = None
            try:
                notices = ingest(db, paths["matches"][0], identities, aliases, log)
                players = profiles(db, identities, aliases)
                seasons = [row[0] for row in db.execute("SELECT DISTINCT season FROM matches ORDER BY season DESC")]
                coverage = list(db.execute("SELECT MIN(date), MAX(date) FROM matches").fetchone())
                if args.auctions:
                    auction_rows = import_auction(paths["auction"][0], players, log, args.publish_auctions)
                require(not log["errors"], f"{len(log['errors'])} import errors. Publication blocked.")
                require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "SQLite integrity check failed")
            finally:
                db.close()
            staged = scratch / "site"
            copytree(ROOT / "site", staged)
            audit_retentions(staged / "retentions.json", identities, log)
            version_parts = [sha(Path(__file__)), str(args.publish_auctions)]
            version_parts.extend(item["sha256"] for key, item in log["sources"].items()
                                 if key != "auction" or args.publish_auctions)
            version = hashlib.sha256("".join(version_parts).encode()).hexdigest()[:16]
            data = staged / "data" / "v1" / version
            data.mkdir(parents=True)
            (data / "source-notices.txt").write_text(CREDIT + "\n" + LICENSE + "\n\n" + "\n".join(notices), encoding="utf-8")
            index = []
            player_dir = data / "players"
            player_dir.mkdir()
            for player in players:
                require(re.fullmatch(r"[a-zA-Z0-9]+", player["id"]), "Unsafe player ID")
                json_file(player_dir / f"{player['id']}.json", player)
                index.append({key: player[key] for key in ("id", "name", "aliases")})
            json_file(data / "index.json", index)
            json_file(data / "benchmarks.json", league_phase_benchmarks(players))
            with (data / "players.csv").open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                keys = list(metrics([0]*7))
                writer.writerow(["player_id", "player_name", "season", "matches", *keys, "source", "license"])
                for player in players:
                    for season, stats in player["periods"].items():
                        writer.writerow([player["id"], player["name"], season, stats["matches"],
                                         *(stats[key] for key in keys), CREDIT, LICENSE])
            if auction_rows is not None:
                json_file(local / "auction-results.json", auction_rows)
            log["status"] = "passed"
            log["finished_utc"] = datetime.now(timezone.utc).isoformat()
            public_log = {key: value for key, value in log.items() if key != "sources"} | {
                "sources": {key: value for key, value in log["sources"].items() if key != "auction"}}
            if args.publish_auctions and args.auctions:
                public_log["sources"]["auction"] = log["sources"]["auction"]
            # Private auction validation messages can contain filenames or source details.
            if args.auctions and not args.publish_auctions:
                public_log["warnings"] = [item for item in log["warnings"]
                                          if not item["where"].startswith(Path(args.auctions).name + ":")]
            json_file(data / "logbook.json", public_log)
            snapshot_manifest = {
                "schema_version": 1, "version": version, "path": f"data/v1/{version}/",
                "players": len(players), "matches": log["matches"]["accepted"], "seasons": seasons,
                "coverage": coverage, "built_utc": log["finished_utc"], "credit": CREDIT, "license": LICENSE,
                "auctions": bool(args.auctions and args.publish_auctions)}
            json_file(staged / "data" / "manifest.json", snapshot_manifest)
            write_offline_dashboard(staged, snapshot_manifest, index, players, public_log, data)
            # Copy immutable data first. The manifest is the switch to the new snapshot.
            output.mkdir(parents=True, exist_ok=True)
            manifest = (staged / "data" / "manifest.json").read_bytes()
            (staged / "data" / "manifest.json").unlink()
            copytree(staged, output, dirs_exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=output / "data", delete=False) as stream:
                manifest_tmp = Path(stream.name)
                stream.write(manifest)
            manifest_tmp.replace(output / "data" / "manifest.json")
            db_path.replace(local / "ipl.sqlite")
        except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile, sqlite3.Error) as exc:
            log["status"] = "failed"
            issue(log, "errors", "build", exc)
        finally:
            log["finished_utc"] = datetime.now(timezone.utc).isoformat()
            json_file(log_path, log)
    print(f"{log['status'].upper()} | {log.get('matches', {}).get('accepted', 0)} matches | "
          f"{len(log['errors'])} errors | {len(log['warnings'])} warnings\nLogbook: {log_path}")
    for error in log["errors"][:10]:
        print(f"{error['where']}: {error['message']}", file=sys.stderr)
    return log["status"] == "passed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=ROOT / "local" / "ipl_json.zip")
    parser.add_argument("--people", default=ROOT / "local" / "people.csv")
    parser.add_argument("--names", default=ROOT / "local" / "names.csv")
    parser.add_argument("--auctions", help="Optional source-attributed auction CSV, private by default")
    parser.add_argument("--publish-auctions", action="store_true", help="Include auction rows in the public dashboard")
    parser.add_argument("--output", default=ROOT / "dist")
    return 0 if build(parser.parse_args()) else 1


if __name__ == "__main__":
    sys.exit(main())

