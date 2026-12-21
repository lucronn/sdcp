"""Rebuild the deck player from the previous public card-memory notebook."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(previous, output):
    identity = json.loads((HERE / "identity.json").read_bytes())
    raw = previous.read_bytes()
    assert sha256(raw).hexdigest() == identity["previous"]
    book = json.loads(raw)
    (cell,) = (c for c in book["cells"] if c["id"] == "card-pairs")
    source = (HERE / "card_pairs.py").read_bytes()
    assert sha256(source).hexdigest() == identity["reader"]
    cell["source"] = ("%%writefile card_pairs.py\n" + source.decode()).splitlines(True)
    notebook = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(notebook).hexdigest() == identity["candidate"]
    output.write_bytes(notebook)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    build(**vars(parser.parse_args()))
