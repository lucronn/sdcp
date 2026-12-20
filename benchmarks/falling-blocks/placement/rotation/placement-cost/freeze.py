"""Build from a staged copy of the selected source and check the single changed cell."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def build(stage, output):
    ids = json.loads((HERE / "identity.json").read_bytes())
    builder, module = stage / "build_submission.py", stage / "falling_blocks.py"
    assert sha256(module.read_bytes()).hexdigest() == ids["previous_module"]
    assert sha256((stage / "agent.py").read_bytes()).hexdigest() == ids["agent"]
    books = []
    for role in ("previous", "candidate"):
        if role == "candidate":
            subprocess.run(
                ["patch", "-s", "-p1", "-i", str(HERE / "landing-scores.patch")],
                cwd=stage,
                check=True,
            )
        dest = output / (role + ".ipynb")
        if dest.exists():
            raise FileExistsError(dest)
        subprocess.run([sys.executable, builder, dest], cwd=stage, check=True)
        assert sha256(dest.read_bytes()).hexdigest() == ids[role]
        books.append(json.loads(dest.read_bytes()))
    old, new = books
    changed = [
        c["id"] for c, d in zip(old["cells"], new["cells"], strict=True) if c != d
    ]
    assert changed == ["falling-blocks"]
    cell = next(c for c in new["cells"] if c["id"] == changed[0])
    assert (
        "".join(cell["source"]).encode()
        == b"%%writefile falling_blocks.py\n" + module.read_bytes()
    )
    assert sha256(module.read_bytes()).hexdigest() == ids["candidate_module"]
    assert {k: v for k, v in old.items() if k != "cells"} == {
        k: v for k, v in new.items() if k != "cells"
    }
    return dict(
        **ids, changed=changed, builder=sha256(builder.read_bytes()).hexdigest()
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    print(json.dumps(build(a.stage.resolve(), a.output.resolve()), indent=2))
