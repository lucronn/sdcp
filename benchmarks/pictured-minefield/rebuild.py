"""Rebuild the frozen trial with the source archive of its public parent."""

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def rebuild(archive):
    pins = json.loads((HERE / "frozen.json").read_bytes())
    assert digest(archive) == pins["parent_source"]
    assert (
        digest(HERE / "entrant.patch") == pins["patch"]
        and digest(HERE / "minefield.py") == pins["module"]
    )
    with TemporaryDirectory() as temp:
        work = Path(temp)
        with tarfile.open(archive) as tar:
            tar.extractall(work, filter="data")
        notebook = work / "built.ipynb"
        build = [sys.executable, "build_submission.py", notebook]
        subprocess.run(build, cwd=work, check=True)
        assert digest(notebook) == pins["release"]
        subprocess.run(
            ["git", "apply", str(HERE / "entrant.patch")], cwd=work, check=True
        )
        shutil.copy2(HERE / "minefield.py", work)
        subprocess.run(build, cwd=work, check=True)
        assert digest(notebook) == pins["trial"] == digest(HERE / "trial.ipynb")
    print("Rebuilt the released and trial notebooks byte for byte.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source_archive", type=Path)
    rebuild(cli.parse_args().source_archive)
