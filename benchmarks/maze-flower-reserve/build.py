"""Rebuild the frozen notebook from its immediate parent and unified source patch."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def build(parent_path, result):
    study = Path(__file__).resolve().parent
    ids = json.loads((study / "identity.json").read_bytes())
    parent = parent_path.read_bytes()
    patch = (study / "reserve-step.patch").read_bytes()
    assert (
        sha256(parent).hexdigest() == ids["parent"]
        and sha256(patch).hexdigest() == ids["patch"]
    )
    notebook = json.loads(parent)
    (cell,) = [c for c in notebook["cells"] if c.get("id") == "agent"]
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert (
        magic == "%%writefile agent.py"
        and sha256(source.encode()).hexdigest() == ids["parent_agent"]
    )
    with TemporaryDirectory() as scratch:
        file = Path(scratch) / "agent.py"
        file.write_text(source)
        subprocess.run(["patch", "-s", "-p1"], cwd=scratch, input=patch, check=True)
        source = file.read_text()
    assert sha256(source.encode()).hexdigest() == ids["candidate_agent"]
    compile(source, "frozen participant", "exec")
    cell["source"] = (magic + "\n" + source).splitlines(True)
    payload = (json.dumps(notebook, indent=1) + "\n").encode()
    assert sha256(payload).hexdigest() == ids["candidate"]
    result.write_bytes(payload)
    print(ids["candidate"])


if __name__ == "__main__":
    build(*(Path(p).resolve() for p in sys.argv[1:]))
