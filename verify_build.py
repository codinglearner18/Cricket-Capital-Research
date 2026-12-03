"""Check a built Pages artifact, including relative URLs from a project subpath."""
import csv
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

from ccr import ROOT, require


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=ROOT)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}/dist/"
            def fetch(path):
                with urlopen(base + path, timeout=10) as result:
                    return result.read()

            html = fetch("").decode()
            require('src="app.js"' in html and 'href="style.css"' in html, "Relative assets missing")
            require(fetch("app.js") and fetch("style.css"), "Empty frontend asset")
            manifest = json.loads(fetch("data/manifest.json"))
            path = manifest["path"]
            require(manifest["schema_version"] == 1 and path == f"data/v1/{manifest['version']}/",
                    "Invalid manifest")
            data = ROOT / "dist" / path
            log = json.loads(fetch(path + "logbook.json"))
            require(log["reconciliation"]["passed"] and not log["errors"], "Import validation failed")
            require(log["matches"]["accepted"] == manifest["matches"], "Match count mismatch")
            players = json.loads(fetch(path + "index.json"))
            ids = {item["id"] for item in players}
            require(len(ids) == len(players) == manifest["players"], "Player identity mismatch")
            with (data / "players.csv").open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            require(ids == {row["player_id"] for row in rows}, "CSV coverage mismatch")
            require(len({(row["player_id"], row["season"]) for row in rows}) == len(rows), "Duplicate CSV rows")
            for player in players:
                profile = json.loads((data / "players" / f"{player['id']}.json").read_text(encoding="utf-8"))
                require(profile["id"] == player["id"] and profile["name"] == player["name"], "Profile identity mismatch")
                require("All" in profile["periods"], "Career stats missing")
                for stats in profile["periods"].values():
                    for key in ("runs", "faced", "outs", "legal", "conceded", "wickets", "boundaries"):
                        require(stats[key] == sum(phase[key] for phase in stats["phases"].values()),
                                f"Phase totals mismatch for {player['id']} {key}")
                if not manifest["auctions"]:
                    require(not profile["auctions"], "Private auction row leaked")
            require(fetch(path + f"players/{players[0]['id']}.json"), "Profile route missing")
            require(fetch(path + "source-notices.txt"), "Source notices missing")
        finally:
            server.shutdown()
            thread.join()
    print(f"PASS: Pages subpath, assets, reconciliation, {len(ids)} profiles and {len(rows)} CSV rows")


if __name__ == "__main__":
    main()

