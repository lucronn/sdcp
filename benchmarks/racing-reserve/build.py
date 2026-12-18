"""Rebuild the single changed cell from the pinned parent notebook and published patch."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def build(parent, target, evidence=HERE, patch_name="reserve.patch"):
    ids = json.loads((evidence / "identity.json").read_bytes())
    source = parent.read_bytes()
    assert sha256(source).hexdigest() == ids["parent"]
    patch = (evidence / patch_name).read_bytes()
    assert sha256(patch).hexdigest() == ids["patch"]
    notebook = json.loads(source)
    [cell] = [c for c in notebook["cells"] if c["id"] == "agent"]
    magic, agent = "".join(cell["source"]).split("\n", 1)
    assert (
        magic == "%%writefile agent.py"
        and sha256(agent.encode()).hexdigest() == ids["parent_agent"]
    )
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "agent.py"
        path.write_text(agent)
        subprocess.run(["git", "apply", "-"], input=patch, cwd=tmp, check=True)
        new = path.read_bytes()
    assert sha256(new).hexdigest() == ids["candidate_agent"]
    cell["source"] = (magic + "\n" + new.decode()).splitlines(keepends=True)
    payload = (json.dumps(notebook, indent=1) + "\n").encode()
    assert sha256(payload).hexdigest() == ids["candidate"]
    with target.open("xb") as dest:
        dest.write(payload)
    print(ids["candidate"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--evidence", type=Path, default=HERE)
    parser.add_argument("--patch", default="reserve.patch")
    args = parser.parse_args()
    build(args.parent, args.target, args.evidence, args.patch)
