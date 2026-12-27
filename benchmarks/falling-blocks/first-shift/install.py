"""Install the first-shift change on the frozen paired-drop and early-tap notebook."""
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
EARLY = HERE.parent / "early-reveal"
sys.path.insert(0, str(EARLY))
from make import BENCH
from host import read


def install(parent, kit, output):
    pins = read(EARLY / "packages.json")["combined"]
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Unexpected source archive")
    package = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        (folder / "package.json").write_text(json.dumps(pins))
        with tarfile.open(parent) as archive:
            archive.extract("falling_blocks.py", folder, filter="data")
        subprocess.run(["git", "apply", HERE / "first-shift.patch"], cwd=folder, check=True)
        return package(parent, kit, output, base=folder, updates={
            folder / "falling_blocks.py": "falling_blocks.py",
            HERE / "test_first_shift.py": "tests/test_first_shift.py",
        })


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("parent", "kit", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    print(json.dumps(install(**vars(parser.parse_args())), indent=2))
