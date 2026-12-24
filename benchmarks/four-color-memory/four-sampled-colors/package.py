"""Rebuild the experimental notebook from its published, pinned parent source."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "racing-health/racing-side-clearance"))
from release_package import digest, pack_staged, read
import shutil
import subprocess
import tarfile


def build(source, kit, output):
    parent = read(HERE / "parent.json")
    candidate = read(HERE / "builds.json")["trial"]
    assert digest(source) == parent["source"]
    output.mkdir(parents=True)
    staged = output / "staged"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "reader.patch"], cwd=staged, check=True)
    assert digest(staged / "flash_sequence.py") == candidate["flash_sequence"]
    shutil.copyfile(HERE / "test_registered_samples.py", staged / "tests/test_registered_samples.py")
    return pack_staged(staged, kit, output, parent, candidate)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(build(args.source.resolve(), args.kit.resolve(), args.output.resolve()))
