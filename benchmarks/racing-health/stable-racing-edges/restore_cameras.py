"""Restore the nine original camera recordings used for the CPU and steering comparison."""

from argparse import ArgumentParser
from pathlib import Path
import sys

from edge_probe import PREVIOUS, read

sys.path.insert(0, str(PREVIOUS.parent / "visible-lookahead"))
from race_archives import unpack_archive


def restore(two_tick_assets, earlier_assets, output):
    measured = read(PREVIOUS / "results.json")["roads"]
    groups = read(PREVIOUS / "archives.json")["groups"]
    output.mkdir()
    live = output / "live"
    live.mkdir()
    for name, row in measured.items():
        entry = groups[row["selected"]][name]
        unpack_archive(entry, two_tick_assets / entry["asset"], live / name)
    [road] = [
        n for n, r in measured.items() if not r["predicted_path"]["pictures_matched"]
    ]
    reference = read(PREVIOUS / "expected-paths.json")[road]
    before = read(PREVIOUS.parent / "sideways-before-up/archives.json")["groups"]
    [entry] = [
        g[road]
        for g in before.values()
        if road in g and g[road]["sha256"] == reference["source_sha256"]
    ]
    folder = output / "reference"
    folder.mkdir()
    unpack_archive(entry, earlier_assets / entry["asset"], folder / road)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("two_tick_assets", "earlier_assets", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    restore(
        args.two_tick_assets.resolve(),
        args.earlier_assets.resolve(),
        args.output.resolve(),
    )
