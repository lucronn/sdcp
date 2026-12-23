"""Verify the published sideways-steering practice experiment."""

from argparse import ArgumentParser
from pathlib import Path

from choices import CASES, HERE, ROAD
from experiment import PARENT, intervention
from registered_verification import verify_runs


def verify(assets, source, kit, output):
    verify_runs(
        assets,
        source,
        kit,
        output,
        study=HERE,
        parent=PARENT,
        cases=CASES,
        road=ROAD,
        intervention=intervention,
        measurement="timing.py",
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ("assets", "source", "kit", "new_output"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    verify(
        a.assets.resolve(), a.source.resolve(), a.kit.resolve(), a.new_output.resolve()
    )
