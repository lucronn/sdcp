"""Apply the requested-count change to the pinned practice source and test the package."""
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
BASE = BENCH / "racing-health/visible-bottom"


def build(parent, kit, output):
    pins = json.loads((BASE / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Unexpected contest source archive")
    pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as directory:
        module = Path(directory) / "ring_stack.py"
        with tarfile.open(parent) as archive:
            module.write_bytes(archive.extractfile(module.name).read())
        subprocess.run(["patch", "-p1", "-i", HERE / "count.patch"], cwd=directory, check=True)
        return pack(parent, kit, output, base=BASE, updates={
            module: module.name, HERE / "test_requested_count.py": "tests/test_requested_count.py",
        })


if __name__ == "__main__":
    print(json.dumps(build(*(Path(s).resolve() for s in sys.argv[1:])), indent=2))
