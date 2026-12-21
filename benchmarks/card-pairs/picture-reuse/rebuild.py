"""Apply the published reader changes to the exact previously selected notebook."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from measure import BOOKS, HERE


def build(previous, output, source=None):
    raw = previous.read_bytes()
    assert sha256(raw).hexdigest() == BOOKS["installed"]
    book = json.loads(raw)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        modified = {}
        for cell in book["cells"]:
            magic, _, body = "".join(cell["source"]).partition("\n")
            if magic in ("%%writefile agent.py", "%%writefile card_pairs.py"):
                name = magic.split()[1]
                (root / name).write_text(body)
                modified[name] = cell
        assert len(modified) == 2
        subprocess.run(["patch", "-s", "-p0", "-i", str(HERE / "reader.patch")], cwd=root, check=True)
        for name, cell in modified.items():
            data = (root / name).read_text()
            cell["source"] = (f"%%writefile {name}\n" + data).splitlines(keepends=True)
            if source:
                (source / name).write_text(data)
    data = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(data).hexdigest() == BOOKS["candidate"]
    output.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", type=Path, help="Also emit the two patched modules to this directory")
    build(**vars(parser.parse_args()))
