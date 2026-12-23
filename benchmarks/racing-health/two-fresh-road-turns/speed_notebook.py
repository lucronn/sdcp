"""Build the original camera driver and its cost-ordered route-search notebook."""

from argparse import ArgumentParser
from pathlib import Path
import json

from experiment import HEALTH, HERE, PRIOR, read
from race import build_case


def source(name):
    frozen = (
        "\n\n"
        + (HEALTH / "refill-reach/pictured_escape.py").read_text()
        + "\n\n"
        + (PRIOR / "camera_driver.py").read_text()
    )
    if name == "original":
        return frozen
    assert name == "ranked"
    return (
        frozen
        + "\n\n"
        + (HERE / "ranked_route.py").read_text()
        + """

def longest(clear, car, prefix, stripe):
    return ranked_route(clear, car, prefix, stripe, keys=KEYS, translate=translate, horizon=HORIZON)
"""
    )


def build(base, output):
    identities = {
        name: build_case(base, output / name, name, source)
        for name in ("original", "ranked")
    }
    assert identities["original"] == read(PRIOR / "builds.json")["camera-target"]
    return identities


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = build(a.base.resolve(), a.output.resolve())
    dest = HERE / "speed-builds.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print(data)
