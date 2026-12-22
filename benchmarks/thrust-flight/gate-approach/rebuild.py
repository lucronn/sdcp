"""Rebuild the selected notebook, the reader-only comparison and the steering trial."""

import json
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "protocol.json").read_bytes())


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def build(folder, book):
    subprocess.run(
        [sys.executable, "build_submission.py", book], cwd=folder, check=True
    )
    return digest(book)


def prepare(source, work, asset):
    assert digest(source) == PINS["source"] and digest(asset) == PINS["trial"]
    other = HERE.parent / "pillar-reader"
    patches = (other / "paired-pillars.patch", HERE / "gate-approach.patch")
    assert (
        digest(patches[0])
        == json.loads((other / "protocol.json").read_bytes())["patch"]
    )
    assert digest(patches[1]) == PINS["patch"]
    result = {}
    for role in ("released", "trial"):
        folder = work / role
        folder.mkdir()
        with tarfile.open(source) as tar:
            tar.extractall(folder, filter="data")
        book = work / (role + ".ipynb")
        if role == "trial":
            for patch in patches:
                subprocess.run(["patch", "-p1", "-i", patch], cwd=folder, check=True)
                if patch == patches[0]:
                    assert (
                        build(folder, work / "reader-only.ipynb") == PINS["reader_only"]
                    )
        assert build(folder, book) == PINS[role]
        if role == "trial":
            assert book.read_bytes() == asset.read_bytes()
        (native,) = [
            c
            for c in json.loads(book.read_bytes())["cells"]
            if c["id"] == "native-helpers"
        ]
        subprocess.run(
            [
                sys.executable,
                "-c",
                "".join(native["source"]) + "\nassert all(results.values())",
            ],
            cwd=folder,
            check=True,
        )
        result[role] = folder
    return result
