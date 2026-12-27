"""Rebuild the strip reader from the exact source of the selected notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = HERE.parent / "common-step"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build_trial(archive, kit, output):
    if digest(archive) != read(PARENT / "package.json")["source"]:
        raise ValueError("Unexpected maze-common-step source")
    build = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        with tarfile.open(archive) as source:
            for name in ("agent.py", "jpeg_rows.py", "jpeg_rows.c"):
                source.extract(name, work, filter="data")
        subprocess.run(["git", "apply", HERE / "window.patch"], cwd=work, check=True)
        updates = {f: f.name for f in work.iterdir()}
        updates[HERE / "test_terrain_window.py"] = "tests/test_terrain_window.py"
        return build(archive, kit, output, base=PARENT, updates=updates)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("archive", "kit", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    print(json.dumps(build_trial(args.archive, args.kit, args.output), indent=2))
