"""Build the original and trial notebooks from the published source and check their exact bytes."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORIGINAL = (
    HERE.parents[1] / "worded-game-starts/block-court/horizontal-steps/qualification"
)
SOURCE = ORIGINAL / "practice-source.tar.gz"


def rebuild(work, sdk=None):
    frozen = json.loads((HERE / "frozen.json").read_bytes())
    selected = json.loads((ORIGINAL / "selected.json").read_bytes())
    assert selected["selected"] == frozen["parent"]
    assert sha256(SOURCE.read_bytes()).hexdigest() == selected["source_sha256"]
    for role, identity in frozen.items():
        dest = work / role
        dest.mkdir(parents=True)
        with tarfile.open(SOURCE) as package:
            package.extractall(dest, filter="data")
        if role == "trial":
            subprocess.run(
                ["patch", "-p1", "-i", str(HERE / "reader.patch")], cwd=dest, check=True
            )
        book = dest / "sdcp-contest.ipynb"
        subprocess.run(
            [sys.executable, "build_submission.py", book], cwd=dest, check=True
        )
        assert sha256(book.read_bytes()).hexdigest() == identity
        (cell,) = [
            c
            for c in json.loads(book.read_bytes())["cells"]
            if c["id"] == "native-helpers"
        ]
        subprocess.run(
            [
                sys.executable,
                "-c",
                "".join(cell["source"]) + "\nassert all(results.values())",
            ],
            cwd=dest,
            check=True,
        )
        if sdk is not None:
            with (dest / "suite.log").open("w") as out:
                subprocess.run(
                    [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                    cwd=dest,
                    env=dict(os.environ, PYTHONPATH=str(sdk)),
                    stdout=out,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            log = (dest / "suite.log").read_text()
            assert (
                "Ran %d tests" % ({"parent": 504, "trial": 505}[role])
            ) in log and log.endswith("OK\n")
        print(role, identity)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--sdk",
        type=Path,
        help="Extracted public competition SDK for the complete source tests",
    )
    cli.add_argument(
        "--output", type=Path, help="Keep rebuilt source and notebooks here"
    )
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        rebuild(
            args.output.resolve() if args.output else Path(tmp),
            args.sdk.resolve() if args.sdk else None,
        )
