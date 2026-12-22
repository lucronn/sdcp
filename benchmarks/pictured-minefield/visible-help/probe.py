"""Rebuild the one-button diagnostic used on a previously pictured corner."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(path):
    data = (HERE.parent / "trial.ipynb").read_bytes()
    assert (
        sha256(data).hexdigest()
        == "a609c5f009ba2d437c640f2c5a98bd1c688459e1bd83a9091ae0d482a3c56019"
    )
    book = json.loads(data)
    (cell,) = [c for c in book["cells"] if c["id"] == "minefield"]
    source = "".join(cell["source"])
    entry = "    def decide(self, obs, read_number):\n"
    # Measured only for this external diagnostic on the original 900 x 760 image.
    # A contestant must find a control in its own picture.
    instructions = "        if obs.frame == 40:\n            return 'click', {'x': 650, 'y': 650}\n"
    assert source.count(entry) == 1
    cell["source"] = source.replace(entry, entry + instructions).splitlines(
        keepends=True
    )
    path.write_text(json.dumps(book, indent=1) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.output)
