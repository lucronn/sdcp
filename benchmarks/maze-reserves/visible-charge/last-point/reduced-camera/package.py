"""Build the unchanged registered camera candidate and exercise its installation."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from build import BENCH, HERE, digest


def package(archive, kit, output):
    parent = json.loads((HERE.parent / "candidate.json").read_bytes())
    expected = json.loads((HERE / "builds.json").read_bytes())["tile"]
    patch = HERE / "tile.patch"
    if digest(archive) != parent["source"] or digest(patch) != expected["patch"]:
        raise ValueError("Unexpected source or registered patch")
    output.mkdir(parents=True)
    staged = output / "staged"
    with tarfile.open(archive) as tar:
        tar.extractall(staged, filter="data")
    subprocess.run(["patch", "-s", "-p1", "-i", patch], cwd=staged, check=True)
    sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
    from release_package import pack_staged
    return pack_staged(staged, kit, output, parent, expected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archive", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(package(args.archive.resolve(), args.kit.resolve(), args.output.resolve()))
