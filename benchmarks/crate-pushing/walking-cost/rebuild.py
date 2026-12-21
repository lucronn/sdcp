"""Rebuild the measured trial from the released Mac contestant and its one changed cell."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rebuild(base, output):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256(base.read_bytes()).hexdigest() == ids["installed"]
    source = (HERE / "crate_puzzle.py").read_bytes()
    assert sha256(source).hexdigest() == ids["trial_module"]
    book = json.loads(base.read_bytes())
    (cell,) = [c for c in book["cells"] if c["id"] == "crate-puzzle"]
    cell["source"] = ("%%writefile crate_puzzle.py\n" + source.decode()).splitlines(
        keepends=True
    )
    data = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(data).hexdigest() == ids["trial"]
    output.write_bytes(data)
    print(ids["trial"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    rebuild(args.base, args.output)
