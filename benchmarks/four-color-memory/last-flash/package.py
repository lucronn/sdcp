"""Rebuild the registered last-flash notebook from the selected practice source."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = (
    BENCH
    / "worded-game-starts/block-court/shift-descent/pending-shifts/selection/release.json"
)
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def package(source, kit, root):
    parent = json.loads(SELECTED.read_bytes())
    builds = json.loads((HERE / "builds.json").read_bytes())
    pins = BENCH / "submission-output/public-roster/hosted-linux/inputs.json"
    for name, expected in json.loads(pins.read_bytes())["files"].items():
        if sha256((kit / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"The organizer differs at {name}")
    if sha256(source.read_bytes()).hexdigest() != parent["source"]:
        raise ValueError(
            "Supply the source archive from the pictured-pending-shifts release."
        )
    root.mkdir(parents=True, exist_ok=False)
    staged = root / "staged"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    module = staged / "flash_sequence.py"
    assert (
        sha256(module.read_bytes()).hexdigest() == builds["release"]["flash_sequence"]
    )
    subprocess.run(
        ["patch", "-p1", "-i", HERE / "end-of-cue.patch"], cwd=staged, check=True
    )
    assert sha256(module.read_bytes()).hexdigest() == builds["trial"]["flash_sequence"]
    test = staged / "tests/test_last_flash.py"
    assert not test.exists()
    shutil.copyfile(HERE / test.name, test)
    return pack_staged(staged, kit, root, parent, builds["trial"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "kit", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    print(json.dumps(package(args.source, args.kit, args.output), indent=2))
