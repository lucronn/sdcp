"""Rebuild the contrast-reader notebook from the unmodified selected source package."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(parent, kit, output):
    pins = json.loads((HERE / "builds.json").read_bytes())
    assert sha256(parent.read_bytes()).hexdigest() == pins["parent"]["source"]
    output.mkdir(parents=True)
    staged = output / "staged"
    with tarfile.open(parent) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "reader.patch"], cwd=staged, check=True)
    shutil.copyfile(HERE / "test_contrast_outline.py", staged / "tests/test_contrast_outline.py")
    return pack_staged(staged, kit, output, pins["parent"], pins["trial"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(build(args.source.resolve(), args.kit.resolve(), args.output.resolve()))
