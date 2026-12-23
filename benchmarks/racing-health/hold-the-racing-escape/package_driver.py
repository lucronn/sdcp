"""Rebuild the camera candidate and its portable practice source from the selected release."""

from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import shutil
import sys
import tarfile

from experiment import HEALTH, HERE, PINS, intervention, read

sys.path.insert(0, str(HEALTH / "racing-side-clearance"))
from release_package import pack_staged


def package(parent, kit, output):
    pins = read(PINS / "release.json")
    with parent.open("rb") as f:
        assert file_digest(f, "sha256").hexdigest() == pins["source"]
    output.mkdir()
    staged = output / "staged"
    with tarfile.open(parent) as archive:
        archive.extractall(staged, filter="data")
    with (staged / "agent.py").open("a") as f:
        f.write(intervention("camera-target"))
    shutil.copyfile(
        HERE / "test_camera_escape.py", staged / "tests/test_camera_escape.py"
    )
    ids = read(HERE / "builds.json")["camera-target"]
    return pack_staged(staged, kit, output, pins, ids)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(package(*(getattr(args, n).resolve() for n in ("parent", "kit", "output"))))
