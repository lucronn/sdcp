"""Verify a released game archive and independently reproduce its photographed result."""

import tarfile
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from run import BENCH, CASES, HERE, read, score


def recount(host, case, cache, root, kit=None, source=None):
    root.mkdir(parents=True, exist_ok=False)
    cache.mkdir(parents=True, exist_ok=True)
    if kit is None:
        prepare = run_path(
            str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py")
        )
        prepare["stage"](
            root / "baseline", notebook_release=read(HERE / "release.json")
        )
        kit, source = root / "baseline/kit", root / "baseline/source"
    receipt = read(HERE / "archives.json")
    fetch = run_path(
        str(BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py")
    )["require_asset"]
    archive = fetch(
        cache, receipt["release"], f"{host}-{case}.tar.gz", receipt["files"]
    )
    with tarfile.open(archive) as tar:
        tar.extractall(root / "games", filter="data")
    measured = score(root / "games", case, kit, source, root / "evidence")
    expected = read(HERE / ("mac.json" if host == "mac" else "ubuntu.json"))
    if measured != (expected if host == "mac" else expected[case]):
        raise ValueError(
            "The original pictures and action ledger did not reproduce the published score"
        )
    return measured


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=["ubuntu", "mac"])
    cli.add_argument("case", choices=CASES)
    for name in ("cache", "root"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if args.host == "mac" and args.case != "development":
        cli.error("The Mac ran the development board.")
    report = recount(**vars(args))
    print(
        report["case"],
        {k: (v["confirmed_swaps"], v["won_s"]) for k, v in report["runs"].items()},
    )
