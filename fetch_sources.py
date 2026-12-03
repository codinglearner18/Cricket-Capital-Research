"""Download the official CCR inputs. Existing files are kept unless --refresh is set."""
import argparse
import shutil
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from ccr import IPL, NAMES, PEOPLE, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    local = ROOT / "local"
    local.mkdir(exist_ok=True)
    for url in (IPL, PEOPLE, NAMES):
        target = local / url.rsplit("/", 1)[-1]
        if target.exists() and not args.refresh:
            print(f"Keeping {target.name}")
            continue
        temp = None
        try:
            request = Request(url, headers={"User-Agent": "CricketCapitalResearch/1.0"})
            with urlopen(request, timeout=60) as response:
                with tempfile.NamedTemporaryFile(dir=local, delete=False) as stream:
                    temp = Path(stream.name)
                    shutil.copyfileobj(response, stream)
            temp.replace(target)
            print(f"Downloaded {target.name}")
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

