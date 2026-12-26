"""Restore a published first attempt and compare every measurement with its scorecard."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import tarfile

from run import BENCH, CASES, HERE, read, score


def recount(host, case, cache, work, kit, source):
    work.mkdir(parents=True, exist_ok=False)
    cache.mkdir(parents=True, exist_ok=True)
    expected = read(HERE/(host+".json"))[case]
    files = read(HERE/"archives.json")
    fetch = run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    archive = fetch(cache, files["release"], f"{host}-{case}.tar.gz", files["files"])
    if kit is None:
        stage = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
        stage(work/"released", notebook_release=read(HERE/"release.json"))
        kit, source = work/"released/kit", work/"released/source"
    with tarfile.open(archive) as game:
        game.extractall(work/"games", filter="data")
    result = score(work/"games", case, kit, source, work/"score")
    if result != expected:
        raise ValueError("The reconstructed measurement differs from the published comparison")
    print(host, case, result["checks"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("case", choices=CASES)
    for name in ("cache", "work"):
        cli.add_argument(name, type=Path)
    for name in ("kit", "source"):
        cli.add_argument("--"+name, type=Path)
    args = cli.parse_args()
    if bool(args.source) != bool(args.kit):
        cli.error("Supply both --source and --kit for an already staged organizer.")
    if args.host == "mac" and args.case != "gap-a":
        cli.error("The Mac played gap-a.")
    recount(**vars(args))
