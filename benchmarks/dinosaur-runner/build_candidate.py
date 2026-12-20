"""Rebuild the two-frame jump candidate and check that only one source cell changed."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from build_control import HERE, PARENT


def build(parent, output, *, landing=False):
    data = parent.read_bytes()
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    assert sha256(data).hexdigest() == protocol["notebook"]
    book = json.loads(data)
    (cell,) = [c for c in book["cells"] if c["id"] == "agent"]
    header, before = "".join(cell["source"]).split("\n", 1)
    assert (
        header == "%%writefile agent.py"
        and sha256(before.encode()).hexdigest() == protocol["agent"]
    )
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "agent.py"
        path.write_text(before)
        for patch in (
            ["short-jump.patch", "landing.patch"] if landing else ["short-jump.patch"]
        ):
            subprocess.run(
                ["patch", "-s", "-F", "0", "-p0", "-i", str(HERE / patch)],
                cwd=tmp,
                check=True,
            )
        after = path.read_text()
    compile(after, "agent.py", "exec")
    cell["source"] = (header + "\n" + after).splitlines(keepends=True)
    raw = (json.dumps(book, indent=1) + "\n").encode()
    with output.open("xb") as stream:
        stream.write(raw)
    return {
        "notebook": sha256(raw).hexdigest(),
        "agent": sha256(after.encode()).hexdigest(),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--parent", type=Path, default=PARENT)
    p.add_argument("--landing", action="store_true")
    args = p.parse_args()
    print(json.dumps(build(args.parent, args.output, landing=args.landing), indent=2))
