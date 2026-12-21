"""Rebuild the repair by replacing the single card-reader cell of the first trial."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rebuild(first, target):
    identity = json.loads((HERE / "identity.json").read_bytes())
    raw = first.read_bytes()
    assert sha256(raw).hexdigest() == identity["first"]
    book = json.loads(raw)
    (cell,) = (c for c in book["cells"] if c["id"] == "card-pairs")
    reader = (HERE / "card_pairs.py").read_bytes()
    assert sha256(reader).hexdigest() == identity["reader"]
    cell["source"] = ("%%writefile card_pairs.py\n" + reader.decode()).splitlines(True)
    data = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(data).hexdigest() == identity["candidate"]
    target.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("target", type=Path)
    rebuild(**vars(parser.parse_args()))
