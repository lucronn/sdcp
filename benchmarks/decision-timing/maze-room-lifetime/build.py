"""Rebuild the frozen maze candidate from the installed contest notebook."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1] / "dinosaur-runner/selected.ipynb"


def digest(data):
    return sha256(data).hexdigest()


def build(parent, output):
    payload = parent.read_bytes()
    assert (
        digest(payload)
        == "52a3750acead9832cc8113c01c2c73de5bf75754e0f2d8d284ed98215667d32e"
    )
    book = json.loads(payload)
    (agent,) = [cell for cell in book["cells"] if cell["id"] == "agent"]
    header, source = "".join(agent["source"]).split("\n", 1)
    assert header == "%%writefile agent.py"
    with TemporaryDirectory() as name:
        path = Path(name) / "agent.py"
        path.write_text(source)
        subprocess.run(
            ["patch", "-s", "-F", "0", "-p0", "-i", str(HERE / "ownership.patch")],
            cwd=name,
            check=True,
        )
        changed = path.read_text()
    compile(changed, "agent.py", "exec")
    agent["source"] = (header + "\n" + changed).splitlines(keepends=True)
    candidate = (json.dumps(book, indent=1) + "\n").encode()
    with output.open("xb") as stream:
        stream.write(candidate)
    (grid,) = [cell for cell in book["cells"] if cell["id"] == "grid-routes"]
    module = digest("".join(grid["source"][1:]).encode())
    return {
        "parent": digest(payload),
        "candidate": digest(candidate),
        "parent_agent": digest(source.encode()),
        "agent": digest(changed.encode()),
        "module": module,
        "parent_module": module,
        "selected": digest(payload),
        "selected_agent": digest(source.encode()),
        "candidate_agent": digest(changed.encode()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--parent", type=Path, default=PARENT)
    args = parser.parse_args()
    print(json.dumps(build(args.parent, args.output), indent=2))
