"""Rebuild either April retry experiment from the exact installed contest notebook."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
PARENT = BENCH / "flood-input-recovery/startup/candidate.ipynb"
IDS = json.loads((HERE / "identity.json").read_bytes())


def rebuild(role):
    raw = PARENT.read_bytes()
    assert sha256(raw).hexdigest() == IDS["parent"]
    book = json.loads(raw)
    (cell,) = [c for c in book["cells"] if c["id"] == "agent"]
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert (
        magic == "%%writefile agent.py"
        and sha256(source.encode()).hexdigest() == IDS["parent_agent"]
    )
    with TemporaryDirectory() as directory:
        path = Path(directory) / "agent.py"
        path.write_text(source)
        subprocess.run(
            ["patch", "-s", "-p0", "-i", str(HERE / (role + ".patch"))],
            cwd=directory,
            check=True,
        )
        source = path.read_text()
    assert sha256(source.encode()).hexdigest() == IDS[role + "_agent"]
    compile(source, "agent.py", "exec")
    cell["source"] = (magic + "\n" + source).splitlines(keepends=True)
    rebuilt = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(rebuilt).hexdigest() == IDS[role]
    return rebuilt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("candidate", "setting-only"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_bytes(rebuild(args.role))
