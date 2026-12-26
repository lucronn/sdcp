"""Recount a registered Fifteen comparison from the released camera files."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import tarfile

from audit import measure
from play import HERE

BENCH = HERE.parents[1]
CASES = ("portrait", "landscape", "square")


def read(path):
    return json.loads(path.read_bytes())


def move_hashes(folder):
    hashes = {}
    for role in ("selected", "trial"):
        with (folder / (role + "-swaps.json")).open("rb") as ledger:
            hashes[role] = file_digest(ledger, "sha256").hexdigest()
    return hashes


def recount(host, cache, work, kit=None, source=None):
    cache.mkdir(exist_ok=True, parents=True)
    work.mkdir(parents=True, exist_ok=False)
    if kit is None:
        selected = work / "selected"
        stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
        stage(selected, notebook_release=read(HERE / "release.json"))
        kit, source = selected / "kit", selected / "source"
    asset = run_path(str(BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    archives = read(HERE / "archives.json")
    expected = read(HERE / (host + ".json"))
    for case in CASES:
        name = f"{host}-{case}.tar.gz"
        packed = asset(cache, archives["release"], name, archives["files"])
        live = work / case
        with tarfile.open(packed) as tar:
            tar.extractall(live, filter="data")
        folder = live / "score"
        result = measure(live, case, kit, source, folder)
        if result != expected["cases"][case] or move_hashes(folder) != expected["move_records"][case]:
            raise ValueError(f"The {host} {case} board or move record differs")
    print(f"Reproduced all three {host} pairs and all six move ledgers.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("cache", type=Path)
    cli.add_argument("new_directory", type=Path)
    cli.add_argument("--kit", type=Path)
    cli.add_argument("--source", type=Path)
    args = cli.parse_args()
    if bool(args.kit) != bool(args.source):
        cli.error("Use both --kit and --source when reusing a staged package.")
    recount(args.host, args.cache.resolve(), args.new_directory.resolve(),
            args.kit.resolve() if args.kit else None, args.source.resolve() if args.source else None)
