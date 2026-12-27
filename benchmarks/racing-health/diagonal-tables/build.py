"""Build the single-function trial from the selected source and test the resulting package."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "visible-bottom"
BUILDER = HERE.parents[1] / "flapping-gaps/court-and-opening/flap-window/build.py"


def build(parent, kit, output):
    pins = json.loads((PARENT / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Wrong parent source")
    with TemporaryDirectory() as directory:
        source = Path(directory) / "agent.py"
        with tarfile.open(parent) as archive:
            source.write_bytes(archive.extractfile("agent.py").read())
        subprocess.run(["patch", "-p1", "-i", HERE / "tables.patch"], cwd=directory, check=True)
        return run_path(str(BUILDER))["build"](
            parent, kit, output, base=PARENT, updates={
                source: "agent.py",
                HERE / "test_racing_tables.py": "tests/test_racing_tables.py",
            },
        )


if __name__ == "__main__":
    print(json.dumps(build(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
