"""Rebuild the registered Tetris notebook and test its distributable source."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[4]
PREVIOUS = (
    BENCH / "moving-lanes/transfer/color-reads/learned-bounds/road-margins/release.json"
)
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def package(parent, kit, output):
    pins = json.loads(PREVIOUS.read_bytes())
    if hashlib.sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError(
            "The input must be the public camera-road-margins source archive"
        )
    sdk = BENCH / "submission-output/public-roster/hosted-linux/inputs.json"
    for name, digest in json.loads(sdk.read_bytes())["files"].items():
        if hashlib.sha256((kit / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Organizer kit differs at {name}")
    output.mkdir(parents=True, exist_ok=False)
    staged = output / "staged"
    with tarfile.open(parent) as archive:
        archive.extractall(staged, filter="data")
    for study in (HERE.parents[1], HERE.parent):
        subprocess.run(
            ["patch", "-p1", "-i", study / "falling_blocks.patch"],
            cwd=staged,
            check=True,
        )
    for source, name in (
        (HERE.parents[1] / "test_pair.py", "test_tetris_paired_move.py"),
        (HERE.parent / "test_credit.py", "test_tetris_pending_shift.py"),
    ):
        target = staged / "tests" / name
        if target.exists():
            raise FileExistsError(target)
        shutil.copyfile(source, target)
    trial = json.loads((HERE.parent / "notebooks.json").read_bytes())["revised"]
    return pack_staged(staged, kit, output, pins, {"notebook": trial})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "kit", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    print(json.dumps(package(args.source, args.kit, args.output), indent=2))
