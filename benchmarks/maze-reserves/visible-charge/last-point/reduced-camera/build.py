"""Install the immutable selected practice source and build the reduced-camera notebook."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def build(archive, output, patch):
    pin = json.loads((HERE.parent / "candidate.json").read_bytes())
    if digest(archive) != pin["source"]:
        raise ValueError("Unexpected selected practice source")
    output.mkdir(parents=True)
    folder = output / "source"
    with tarfile.open(archive) as tar:
        tar.extractall(folder, filter="data")
    command = [sys.executable, "build_submission.py", str(output / "sdcp-contest.ipynb")]
    subprocess.run(command, cwd=folder, check=True)
    if digest(output / "sdcp-contest.ipynb") != pin["notebook"]:
        raise ValueError("Source did not reconstruct the selected notebook")
    if patch:
        subprocess.run(["patch", "-s", "-p1", "-i", str(patch)], cwd=folder, check=True)
        subprocess.run(command, cwd=folder, check=True)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](output)
    return digest(output / "sdcp-contest.ipynb")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--patch", type=Path)
    a = cli.parse_args()
    print(build(a.archive.resolve(), a.output.resolve(), a.patch.resolve() if a.patch else None))
