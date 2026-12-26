"""Run both published notebooks continuously across four numbered-puzzle control changes."""

import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from hashlib import file_digest, sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LINE = HERE.parent
TILES = LINE.parent
BENCH = TILES.parent
MIXED = BENCH / "mixed-practice-roster"
FIXTURE = run_path(str(TILES / "arrow-direction/play.py"))
LINE_CONTROLS = run_path(str(LINE / "play.py"))["BRIEF"]
PINS = {
    "selected": TILES / "arrow-direction/release.json",
    "trial": LINE / "candidate.json",
}
ROOMS = {
    "room-a": (3, 418937, "tile", FIXTURE["CONTROLS"]),
    "room-b": (3, 418937, "gap", FIXTURE["CONTROLS"]),
    "room-c": (4, 274913, "click", LINE_CONTROLS),
    "room-d": (3, 418937, "click", FIXTURE["CLICK"]),
}


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def stage(root, upstream, sdk):
    target = root / "kit"
    (target / "assets").mkdir(parents=True)
    for module in ("gga", "kaggle_evaluation"):
        shutil.copytree(
            sdk / module, target / module, ignore=shutil.ignore_patterns("__pycache__")
        )
    games, hashes = {}, {}
    for name, (side, seed, pref, controls) in ROOMS.items():
        with TemporaryDirectory(dir=root) as tmp:
            fixture = FIXTURE["prepare"](
                Path(tmp), upstream, sdk, side, pref, seed=seed
            )
            registry = read(fixture / "games.json")
            shutil.copytree(fixture / "assets", target / "assets" / name)
        games[name] = dict(
            registry["games"]["board"], entry=name + "/fifteen.html", controls=controls
        )
        hashes[name] = sha256(
            (target / "assets" / name / "fifteen.html").read_bytes()
        ).hexdigest()
    write(
        target / "games.json",
        {"default_minutes": 0.5, "default_viewport": [840, 700], "games": games},
    )
    write(target / "fixture-hashes.json", hashes)


def play(package, kit, output, games):
    sys.path.insert(0, str(MIXED))
    run_path(str(MIXED / "play.py"))["play"](
        package / "installed",
        kit,
        package / "sdcp-contest.ipynb",
        output,
        games=",".join(games),
        anonymous=set(games),
        minutes=0.5,
        day=date(2032, 6, 15),
        seed_salt="fifteen-controls",
        record_listener=True,
    )


def compare(args):
    args.root.mkdir(parents=True)
    stage(args.root, args.upstream, args.sdk)
    for role, pin in PINS.items():
        package = getattr(args, role)
        with (package / "sdcp-contest.ipynb").open("rb") as source:
            assert file_digest(source, "sha256").hexdigest() == read(pin)["notebook"]
        with (args.root / (role + ".log")).open("x") as log:
            subprocess.run(
                [
                    sys.executable,
                    __file__,
                    "play",
                    package,
                    args.root / "kit",
                    args.root / role,
                ],
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        print(role, "finished", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode, paths in (
        ("play", ("package", "kit", "root")),
        ("compare", ("root", "upstream", "sdk", "selected", "trial")),
    ):
        cmd = sub.add_parser(mode)
        for name in paths:
            cmd.add_argument(name, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    if args.mode == "compare":
        compare(args)
    else:
        play(args.package, args.kit, args.root, ROOMS)
