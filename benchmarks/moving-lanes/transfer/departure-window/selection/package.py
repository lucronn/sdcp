"""Rebuild the qualified player with the released missed-frame practice launcher."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

STUDY = Path(__file__).resolve().parents[1]
BENCH = STUDY.parents[2]


def package(base, kit, output):
    participants = json.loads((STUDY / "participants.json").read_bytes())
    build = json.loads((STUDY / "builds.json").read_bytes())["trial"]
    if sha256(base.read_bytes()).hexdigest() != participants["practice_archive"]:
        raise ValueError("Expected the released practice-source-v2 archive")
    manifest = BENCH / "submission-output/public-roster/hosted-linux/inputs.json"
    inputs = json.loads(manifest.read_bytes())
    for name, expected in inputs["files"].items():
        if sha256((kit / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected organizer file {name}")
    output.mkdir(parents=True)
    source = output / "staged"
    with tarfile.open(base) as archive:
        archive.extractall(source, filter="data")
    subprocess.run(["patch", "-p1", "-i", STUDY / "player.patch"], cwd=source, check=True)
    test = "test_departure_window.py"
    shutil.copyfile(STUDY / test, source / "tests" / test)
    sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
    from release_package import pack_staged

    record = pack_staged(source, kit, output, {"source": participants["practice_archive"]}, build)
    if record["notebook"] != participants["trial"]:
        raise ValueError("Installed source rebuilt a different notebook")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "kit", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(package(args.base.resolve(), args.kit.resolve(), args.output.resolve()), indent=2))
