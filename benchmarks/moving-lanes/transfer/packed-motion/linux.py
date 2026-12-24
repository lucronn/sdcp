"""Rebuild both notebooks and time the three public color-game cameras on Ubuntu."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import subprocess
import sys

from compare_motion import HERE


def run(root, study=HERE):
    bench = HERE.parents[2]
    policy = json.loads((study / "practice.json").read_bytes())
    prepare = bench / "submission-output/public-roster/hosted-linux/prepare.py"
    staged = root / "staged"
    runpy.run_path(str(prepare))["stage"](staged, notebook_release={
        "release": policy["parent"], "source": policy["source"], "notebook": policy["notebook"],
    })
    source = staged / "source"
    patched_book = runpy.run_path(str(bench / "pictured-minefield/responsive-grid/play.py"))["patched_book"]
    build = json.loads((study / "builds.json").read_bytes())["trial"]["notebook"]
    trial, book = patched_book(root, "packed", source, [study / "reader.patch"], build)
    for path, notebook in [(source, staged / "sdcp-contest.ipynb"), (trial, book)]:
        cell = next(c for c in json.loads(notebook.read_bytes())["cells"] if c["id"] == "native-helpers")
        subprocess.run([sys.executable, "-"], input="".join(cell["source"])+"\nassert all(results.values())",
                       text=True, cwd=path, check=True)
    originals = root / "originals"
    originals.mkdir()
    manifests = [HERE.parent / ("open-bays/combined/may-archive.json" if study == HERE else "onward-logs/may-archive.json"),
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
    if study != HERE:
        commands = {"timing.json": [study / "timings.py", source, staged / "kit", originals, "--candidate", trial]}
    if study == HERE.parent / "traffic-history/hop-region":
        for course in ("may", "july", "august"):
            commands["pixels-" + course + ".json"] = [study / "hop_pixels.py", trial, staged / "kit", originals, course]
    for name, command in commands.items():
        with (evidence / name).open("wb") as output:
            subprocess.run([sys.executable, *command], stdout=output, check=True)
    measured = json.loads((evidence / "timing.json").read_bytes())
    if study == HERE:
        assert measured["passed"], "The native run did not meet the published performance targets"
    else:
        print("Registered timings qualified:", measured["passed"], flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--study", type=lambda value: Path(value).resolve(), default=HERE,
                     choices=(HERE, HERE.parent / "defer-earlier-picture", HERE.parent / "traffic-history", HERE.parent / "traffic-history/hop-region"))
    args = cli.parse_args()
    run(args.root.resolve(), args.study.resolve())
