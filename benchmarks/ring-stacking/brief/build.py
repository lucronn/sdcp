"""Combine the two measured changes starting from the public larger-ring archive."""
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
PREVIOUS = HERE.parent / "requested-count"
RACING = BENCH / "racing-health/diagonal-tables"


def build(parent, kit, output):
    pins = json.loads((PREVIOUS / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Unexpected ring notebook source archive")
    pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as directory:
        agent = Path(directory) / "agent.py"
        rings = Path(directory) / "ring_stack.py"
        with tarfile.open(parent) as archive:
            for path in (agent, rings):
                path.write_bytes(archive.extractfile(path.name).read())
        for patch in (RACING / "tables.patch", RACING / "prepared/readers.patch", HERE / "context.patch"):
            subprocess.run(["patch", "-p1", "-i", patch], cwd=directory, check=True)
        expected = json.loads((RACING / "prepared/package.json").read_bytes())
        if sha256(agent.read_bytes()).hexdigest() != expected["agent"]:
            raise ValueError("Expected the previously measured racing player")
        return pack(parent, kit, output, base=PREVIOUS, updates={
            agent: agent.name, rings: rings.name,
            RACING / "test_racing_tables.py": "tests/test_racing_tables.py",
            RACING / "prepared/test_prepared_readers.py": "tests/test_prepared_readers.py",
            HERE / "test_ring_instructions.py": "tests/test_ring_instructions.py",
        })


if __name__ == "__main__":
    print(json.dumps(build(*(Path(s).resolve() for s in sys.argv[1:])), indent=2))
