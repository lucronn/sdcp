"""Qualify the frozen combined candidate directly against the selected public notebook."""
from argparse import ArgumentParser
import difflib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
FLAGS = HERE.parent
sys.path.insert(0, str(FLAGS.parent))
from stock import qualify


def read(path):
    return json.loads(path.read_bytes())


def prepare(folder, candidate=HERE):
    folder.mkdir(parents=True, exist_ok=True)
    old = read(FLAGS / "practice.json")
    new = read(candidate / "practice.json")
    config = {**new, "parent": old["parent"], "source": old["source"], "notebook": old["notebook"],
              "test_counts": [old["test_counts"][0], new["test_counts"][1]]}
    ids = {"release": read(FLAGS / "builds.json")["release"], "trial": read(candidate / "builds.json")["trial"]}
    assert config["notebook"] == ids["release"]["notebook"]
    for name, value in (("practice.json", config), ("builds.json", ids)):
        (folder / name).write_text(json.dumps(value, indent=2) + "\n")
    first = FLAGS / "first-numbered-frame"
    stages = [FLAGS / "reader.patch", first / "reader.patch"]
    named = "test_minefield_flag_balance.py"
    tests = [first / named]
    if "baseline_patch" in new:
        baseline = (candidate / new["baseline_patch"]).resolve()
        stages.append(baseline)
        tests.append(baseline.parent / read(baseline.parent / "practice.json")["test_file"])
    stages.append(candidate / "reader.patch")
    patches = [stage.read_text() for stage in stages]
    for test in tests:
        lines = test.read_text().splitlines(keepends=True)
        patches.extend(difflib.unified_diff([], lines, "/dev/null", "b/tests/" + test.name))
    (folder / "reader.patch").write_text("".join(patches))
    shutil.copyfile(candidate / new["test_file"], folder / new["test_file"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("study_folder", type=Path)
    cli.add_argument("--play", type=Path)
    cli.add_argument("--candidate-study", type=Path, default=HERE)
    args = cli.parse_args()
    folder = args.study_folder.resolve()
    prepare(folder, args.candidate_study.resolve())
    if args.play:
        qualify(args.play.resolve(), folder)
