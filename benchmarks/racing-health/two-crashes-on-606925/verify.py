"""Rebuild the three notebooks, restore both historical roads, and independently check each native race."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from experiment import CASES, HERE, intervention
from registered_verification import rebuild, restore_attempts, unpack_archive
from original import read, reconstruct
from footprints import measure as measure_footprints


def verify(assets, source, kit, output):
    rebuild(output, source, kit, HERE, HERE, CASES, intervention)
    player = output / "pins/control/player"
    if reconstruct(assets, player, kit) != read(HERE / "original.json"):
        raise ValueError(
            "The original pictures or moves differ from the published comparison"
        )
    manifest = read(HERE.parent / "before-the-descent/archives.json")
    historic = manifest["groups"]["roads"]["width05"]
    original = output / "original"
    unpack_archive(historic, assets / historic["asset"], original)
    if measure_footprints(original / "width05-trial", player, kit) != read(
        HERE / "footprints.json"
    ):
        raise ValueError(
            "The projected footprints differ from the published camera measurements"
        )
    restore_attempts(assets, output, HERE, CASES)
    subprocess.run(
        [
            sys.executable,
            HERE / "measure.py",
            output,
            original / "width05-trial",
            player,
            kit,
            "--check",
        ],
        check=True,
    )
    print("All three notebooks and the published race comparisons reproduced.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("assets", "source", "kit", "new_output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    verify(
        args.assets.resolve(),
        args.source.resolve(),
        args.kit.resolve(),
        args.new_output.resolve(),
    )
