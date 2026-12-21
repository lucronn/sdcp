"""Rebuild the frozen candidate from the frozen start-only notebook."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def rebuild(parent, destination, study=HERE):
    ids = json.loads((study / "identity.json").read_bytes())
    data = parent.read_bytes()
    assert sha256(data).hexdigest() == (ids.get("parent") or ids["start_only"])
    book = json.loads(data)
    (cell,) = (c for c in book["cells"] if c["id"] == "falling-blocks")
    magic, *lines = cell["source"]
    assert magic == "%%writefile falling_blocks.py\n"
    with TemporaryDirectory() as tmp:
        agent = Path(tmp) / "falling_blocks.py"
        agent.write_bytes("".join(lines).encode())
        assert sha256(agent.read_bytes()).hexdigest() == ids["prior_source"]
        subprocess.run(
            ["patch", "-p1", "-i", str(study / "falling_blocks.py.patch")],
            cwd=tmp,
            check=True,
        )
        assert sha256(agent.read_bytes()).hexdigest() == ids["trial_source"]
        cell["source"] = [magic, *agent.read_text().splitlines(keepends=True)]
    result = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(result).hexdigest() == ids["trial"]
    destination.write_bytes(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--study", type=Path, default=HERE)
    args = parser.parse_args()
    rebuild(args.parent, args.destination, args.study.resolve())
