"""Rebuild the registered candidate archive and its notebook from the previous release."""

from copy import copy
import gzip
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BUILDS = json.loads((HERE.parent / "builds.json").read_bytes())
CHANGED = ("mask_windows.c", "mask_windows.py")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def prepare(parent, root):
    patch = HERE.parent / "native-area.patch"
    assert (
        digest(parent) == BUILDS["released_source"] and digest(patch) == BUILDS["patch"]
    )
    package = root / "practice-source.tar.gz"
    with TemporaryDirectory(dir=root) as temp, tarfile.open(parent) as original:
        modified = Path(temp)
        for name in CHANGED:
            (modified / name).write_bytes(original.extractfile(name).read())
        subprocess.run(["patch", "-p1", "-i", patch], cwd=modified, check=True)
        with (
            package.open("xb") as out,
            gzip.GzipFile(fileobj=out, filename="", mode="wb", mtime=0) as gz,
            tarfile.open(fileobj=gz, mode="w|") as bundle,
        ):
            for member in original.getmembers():
                entry = copy(member)
                if member.name in CHANGED:
                    body = (modified / member.name).read_bytes()
                    entry.size = len(body)
                    bundle.addfile(entry, BytesIO(body))
                else:
                    bundle.addfile(
                        entry, original.extractfile(member) if member.isfile() else None
                    )
    checkout = root / "from-package"
    checkout.mkdir()
    with tarfile.open(package) as bundle:
        bundle.extractall(checkout, filter="data")
    notebook = root / "trial.ipynb"
    subprocess.run(
        [sys.executable, "build_submission.py", notebook], cwd=checkout, check=True
    )
    assert digest(notebook) == BUILDS["candidate"]
    (native,) = (
        c
        for c in json.loads(notebook.read_bytes())["cells"]
        if c["id"] == "native-helpers"
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            "".join(native["source"]) + "\nassert all(results.values())",
        ],
        cwd=checkout,
        check=True,
    )
    return {"archive": digest(package), "notebook": digest(notebook)}
