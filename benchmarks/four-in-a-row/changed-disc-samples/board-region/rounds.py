"""Run three independent pairs on the organizer clock, retaining the actual camera."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
GAMES = (
    ("wide", "wide-organizer", "2028-05-11", "wide-board-may11", ("release","trial")),
    ("development", "development-organizer", "2026-12-24", "columns-dec24", ("release","trial")),
    ("transfer", "offline-organizer", "2027-03-02", "columns-mar02", ("trial","release")),
)


def play(out, kits, source, books):
    out.mkdir()
    pins = json.loads((HERE/"builds.json").read_bytes())
    for role, book in books.items():
        assert sha256(book.read_bytes()).hexdigest() == pins[role]["notebook"]
    wide = out/"wide-organizer"
    shutil.copytree(kits/"development-organizer", wide, ignore=shutil.ignore_patterns("__pycache__"))
    manifest = wide/"games.json"
    config = json.loads(manifest.read_bytes())
    assert config["default_viewport"] == [1000,800]
    config["default_viewport"] = [1100,820]
    manifest.write_text(json.dumps(config,indent=2)+"\n")
    for name, kit, date, salt, order in GAMES:
        for role in order:
            folder = out/(name+"-"+role)
            organizer = wide if name == "wide" else kits/kit
            command = [sys.executable, BENCH/"unfamiliar-paddle/play.py", source, organizer,
                       books[role], folder, "columns", "--minutes",".5","--day",date,"--seed-salt",salt]
            with folder.with_suffix(".log").open("x") as log:
                subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
            print(name, role, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("out","kits","source","release","trial"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    play(args.out,args.kits,args.source,{"release":args.release,"trial":args.trial})
