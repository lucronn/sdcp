"""Rebuild each local runner from its preceding version and check its installed files."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source"
PREVIOUS = HERE.parents[1] / "pictured-toggle-puzzle/tile-diagrams/finish"
MODULES = (
    "practice_notebook.py",
    "practice_timing.py",
    "practice_clock_file.py",
    "practice_gc.py",
    "practice_gc_report.py",
)


def snapshot(folder):
    return {name: sha256((folder / name).read_bytes()).hexdigest() for name in MODULES}


def verify():
    for host in ("mac", "linux"):
        previous = json.loads((PREVIOUS / f"{host}-selected/runtime.json").read_bytes())
        runtime = json.loads((HERE / host / "runtime.json").read_bytes())
        installed = json.loads((HERE / host / "installed-sources.json").read_bytes())
        before = gzip.decompress((SOURCE / f"{host}-runner.py.gz").read_bytes())
        assert sha256(before).hexdigest() == previous["practice_runner_sha256"]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            runner = folder / "practice_notebook.py"
            runner.write_bytes(before)
            subprocess.run(
                ["patch", "-s", "-F", "0", "-p0", "-i", str(SOURCE / "runner.patch")],
                cwd=folder,
                check=True,
                capture_output=True,
            )
            compile(runner.read_bytes(), runner.name, "exec")
            assert (
                sha256(runner.read_bytes()).hexdigest()
                == runtime["practice_runner_sha256"]
            )
        assert installed["practice_notebook.py"] == runtime["practice_runner_sha256"]
        for name in MODULES[1:]:
            source = (SOURCE / name).read_bytes()
            compile(source, name, "exec")
            assert installed[name] == sha256(source).hexdigest()
    print("Both installed collectors and host-specific practice runners matched.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, metavar="PRACTICE_DIRECTORY")
    options = parser.parse_args()
    if options.snapshot:
        print(json.dumps(snapshot(options.snapshot), indent=2))
    else:
        verify()
