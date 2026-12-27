"""Compare one local four-game notebook run with the selected Kaggle copy on Mac."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "maze-reserves/harvest-step"
sys.path.insert(0, str(SELECTED))
from check_entry import compare, mac, read
from entry import read_circuit


def verify(cache):
    previous = mac(cache, SELECTED, SELECTED / "mac-entry-archive.json")
    pin = read(HERE / "package.json")
    archive = HERE / "mac-games.zip"
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        with ZipFile(archive) as data:
            data.extractall(folder)
        practice = read(folder / "practice.json")
        assert practice["source_sha256"] == pin["agent"]
        assert practice["practice_seed_salt"] == "selected-entry-dec23"
        games = read_circuit(folder, pin["notebook"], practice_date="2026-12-23")
        details = read(folder / "gga_run_details.json")["per_game_results"]
        timeouts = {game["game_id"]: game["render_stats"]["input_timeouts"] for game in details}
    return dict(selected=read(SELECTED / "hosted.json")["returned_sha256"],
                trial=pin["notebook"], archive=sha256(archive.read_bytes()).hexdigest(),
                **compare(previous, (games, timeouts)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=HERE)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = verify(args.cache)
    if args.check:
        assert report == read(HERE / "starters.json")
        print("Matching starters:", report["passed"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
