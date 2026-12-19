"""Reproduce the trial notebook by updating its pictured-effects reader."""

import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def build(parent, output):
    previous = json.loads((HERE.parent / "split-grid-lines/identity.json").read_bytes())
    raw = parent.read_bytes()
    assert sha256(raw).hexdigest() == previous["candidate"]
    book = json.loads(raw)
    cell, = [c for c in book["cells"] if c["id"] == "tile-toggle"]
    header, old = "".join(cell["source"]).split("\n", 1)
    assert header == "%%writefile tile_toggle.py" and sha256(old.encode()).hexdigest() == previous["module"]
    source = (HERE / "tile_toggle.py").read_bytes()
    compile(source, "tile_toggle.py", "exec")
    cell["source"] = (header + "\n" + source.decode()).splitlines(keepends=True)
    serialized = (json.dumps(book, indent=1) + "\n").encode()
    with output.open("xb") as file:
        file.write(serialized)
    return {"parent": previous["candidate"], "previous_module": previous["module"],
            "parent_agent": previous["candidate_agent"], "candidate_agent": previous["candidate_agent"],
            "candidate": sha256(serialized).hexdigest(), "module": sha256(source).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
