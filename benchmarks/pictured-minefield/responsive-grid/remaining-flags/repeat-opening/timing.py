"""Compare the original counter and tile-reuse parent to the frozen notebook on one camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
FLAGS = HERE.parent


def read(path):
    return json.loads(path.read_bytes())


def checked_book(source, target, expected):
    subprocess.run([sys.executable, "build_submission.py", target], cwd=source, check=True)
    assert sha256(target.read_bytes()).hexdigest() == expected
    cell = next(c for c in read(target)["cells"] if c["id"] == "native-helpers")
    # Rebuild both baseline and trial helpers before starting any timed process.
    command = "".join(cell["source"]) + "\nassert len(results)==6 and all(results.values()), results"
    subprocess.run([sys.executable, "-c", command], cwd=source, check=True)


def run(game, package, archive, scratch):
    expected = read(FLAGS / "release-assets.json")["practice-source.tar.gz"]
    assert package.stat().st_size == expected["bytes"] and sha256(package.read_bytes()).hexdigest() == expected["sha256"]
    scratch.mkdir()
    original = scratch / "original-counter"
    with tarfile.open(package) as sources:
        sources.extractall(original, filter="data")
    faster = scratch / "tile-reader"
    shutil.copytree(game / "staged/source", faster)
    subprocess.run(["patch", "-p1", "-i", FLAGS / "unchanged-squares/reader.patch"], cwd=faster, check=True)
    candidate = game / "trial-source"
    ids = {}
    for name, source, config in (("counter", original, FLAGS), ("tiles", faster, FLAGS / "unchanged-squares"),
                                 ("candidate", candidate, HERE)):
        ids[name] = read(config / "builds.json")["trial"]["notebook"]
        checked_book(source, scratch / (name + ".ipynb"), ids[name])
    results = {}
    for label, source in (("counter_to_candidate", original), ("tiles_to_candidate", faster)):
        result = json.loads(subprocess.check_output([sys.executable, FLAGS / "first-numbered-frame/cold_opening.py",
                                                     "--original", source, "--candidate", candidate, archive]))
        results[label] = result
    report = {"books": ids, "native_helpers_per_notebook": 6, "comparisons": results}
    (game / "captures/c/cold-comparison.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("game", "package", "camera", "scratch"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    run(*(getattr(args, name).resolve() for name in ("game", "package", "camera", "scratch")))
