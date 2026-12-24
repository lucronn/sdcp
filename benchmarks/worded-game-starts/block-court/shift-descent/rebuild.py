"""Rebuild the candidate from the public release, changing its single contestant cell."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def rebuild(release, output, pending=False):
    study = HERE / "pending-shifts" if pending else HERE
    ids = json.loads((study / "notebooks.json").read_bytes())
    original = release.read_bytes()
    if sha256(original).hexdigest() != ids["candidate" if pending else "release"]:
        raise ValueError("Input does not match the registered parent notebook")
    book = json.loads(original)
    (cell,) = (c for c in book["cells"] if c["id"] == "falling-blocks")
    header, *source = cell["source"]
    assert header == "%%writefile falling_blocks.py\n"
    with TemporaryDirectory() as folder:
        module = Path(folder) / "falling_blocks.py"
        module.write_text("".join(source))
        with (study / "falling_blocks.patch").open("rb") as patch:
            subprocess.run(["patch", "-s", "-p1"], stdin=patch, cwd=folder, check=True)
        cell["source"] = [header, *module.read_text().splitlines(keepends=True)]
    result = (json.dumps(book, indent=1) + "\n").encode()
    if sha256(result).hexdigest() != ids["revised" if pending else "candidate"]:
        raise ValueError("The rebuilt notebook differs from the one used in the games")
    with output.open("xb") as stream:
        stream.write(result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--pending",
        action="store_true",
        help="Apply the correction to the first candidate.",
    )
    args = cli.parse_args()
    rebuild(args.release, args.output, args.pending)
