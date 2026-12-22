"""Rebuild both notebooks and time the three public color-game cameras on Ubuntu."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import subprocess
import sys

from compare_motion import HERE, PINS


def run(root):
    bench = HERE.parents[2]
    policy = json.loads((HERE / "practice.json").read_bytes())
    prepare = bench / "submission-output/public-roster/hosted-linux/prepare.py"
    staged = root / "staged"
    runpy.run_path(str(prepare))["stage"](staged, notebook_release={
        "release": policy["parent"], "source": policy["source"], "notebook": policy["notebook"],
    })
    source = staged / "source"
    patched_book = runpy.run_path(str(bench / "pictured-minefield/responsive-grid/play.py"))["patched_book"]
    trial, book = patched_book(root, "packed", source, [HERE / "reader.patch"], PINS["revised"])
    for path, notebook in [(source, staged / "sdcp-contest.ipynb"), (trial, book)]:
        cell = next(c for c in json.loads(notebook.read_bytes())["cells"] if c["id"] == "native-helpers")
        subprocess.run([sys.executable, "-"], input="".join(cell["source"]), text=True, cwd=path, check=True)
    originals = root / "originals"
    originals.mkdir()
    manifests = [HERE.parent / "open-bays/combined/may-archive.json",
                 HERE.parent / "onward-logs/july-archive.json", HERE.parent / "onward-logs/august-archive.json"]
    for manifest in manifests:
        (name, meta), = json.loads(manifest.read_bytes()).items()
        archive = originals / name
        url = "https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/" + name
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", archive, url], check=True)
        assert archive.stat().st_size == meta["bytes"]
        with archive.open("rb") as handle:
            assert file_digest(handle, "sha256").hexdigest() == meta["sha256"]
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", originals], check=True)
    evidence = root / "motion"
    evidence.mkdir()
    commands = {
        "shifts.json": [HERE / "compare_motion.py", source, trial, staged / "kit", originals],
        "timing.json": [HERE / "timing.py", source, staged / "kit", originals, "--candidate", trial],
    }
    for name, command in commands.items():
        with (evidence / name).open("wb") as output:
            subprocess.run([sys.executable, *command], stdout=output, check=True)
    measured = json.loads((evidence / "timing.json").read_bytes())
    assert measured["passed"], "The native run did not meet the published performance targets"


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    run(cli.parse_args().root.resolve())
