"""Rebuild the guarded contest notebook from the published two-picture trial."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


def build(first, output, sdk=None):
    source = (
        first.parents[1]
        / "worded-game-starts/block-court/horizontal-steps/qualification"
    )
    archive = source / "practice-source.tar.gz"
    assert (
        sha256(archive.read_bytes()).hexdigest()
        == json.loads((source / "selected.json").read_bytes())["source_sha256"]
    )
    here = Path(__file__).resolve().parent
    output.mkdir(parents=True)
    with tarfile.open(archive) as pkg:
        pkg.extractall(output, filter="data")
    book = output / "sdcp-contest.ipynb"
    for patch, record in [
        (first / "reader.patch", first / "frozen.json"),
        (here / "guard.patch", here / "frozen.json"),
    ]:
        subprocess.run(["patch", "-p1", "-i", str(patch)], cwd=output, check=True)
        subprocess.run(
            [sys.executable, "build_submission.py", book], cwd=output, check=True
        )
        assert (
            sha256(book.read_bytes()).hexdigest()
            == json.loads(record.read_bytes())["trial"]
        )
    (cell,) = [
        c for c in json.loads(book.read_bytes())["cells"] if c["id"] == "native-helpers"
    ]
    subprocess.run(
        [
            sys.executable,
            "-c",
            "".join(cell["source"]) + "\nassert all(results.values())",
        ],
        cwd=output,
        check=True,
    )
    if sdk is not None:
        import os

        with (output / "suite.txt").open("w") as log:
            subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                cwd=output,
                check=True,
                env=dict(os.environ, PYTHONPATH=str(sdk)),
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        suite = (output / "suite.txt").read_text()
        assert "Ran 506 tests" in suite and suite.endswith("OK\n")
    print("Guarded notebook", sha256(book.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--first", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--output", type=Path)
    cli.add_argument("--sdk", type=Path)
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        build(
            args.first.resolve(),
            args.output.resolve() if args.output else Path(tmp) / "build",
            args.sdk.resolve() if args.sdk else None,
        )
