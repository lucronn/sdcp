"""Rebuild the placement notebook and change only its falling-block controller."""

import argparse
import json
import subprocess
import sys
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(project, work):
    spec = spec_from_file_location("placement_build", HERE.parent / "build.py")
    parent = module_from_spec(spec)
    spec.loader.exec_module(parent)
    stage, before, after = (
        work / "stage",
        work / "placement.ipynb",
        work / "rotation.ipynb",
    )
    identity = parent.build(project, stage, before)
    previous = json.loads((HERE.parent / "identity.json").read_text())
    assert identity == previous and not after.exists()
    subprocess.run(
        ["patch", "-p1", "-i", str(HERE / "rotation.patch")],
        cwd=stage,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    subprocess.run([sys.executable, stage / "build_submission.py", after], check=True)
    a, b = (json.loads(path.read_bytes()) for path in (before, after))
    assert {k: v for k, v in a.items() if k != "cells"} == {
        k: v for k, v in b.items() if k != "cells"
    }
    assert [c["id"] for c in a["cells"]] == [c["id"] for c in b["cells"]]
    assert [x["id"] for x, y in zip(a["cells"], b["cells"], strict=True) if x != y] == [
        "falling-blocks"
    ]
    module = (stage / "falling_blocks.py").read_bytes()
    cell = next(c for c in b["cells"] if c["id"] == "falling-blocks")
    assert (
        "".join(cell["source"]).encode() == b"%%writefile falling_blocks.py\n" + module
    )
    return dict(
        previous=identity["candidate"],
        candidate=sha256(after.read_bytes()).hexdigest(),
        previous_module=identity["module"],
        candidate_module=sha256(module).hexdigest(),
        agent=identity["agent"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("work", type=Path)
    a = parser.parse_args()
    print(json.dumps(build(a.project.resolve(), a.work.resolve()), indent=2))
