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


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    old = read(FLAGS / "practice.json")
    new = read(HERE / "practice.json")
    config = {**new, "parent": old["parent"], "source": old["source"], "notebook": old["notebook"],
              "test_counts": [old["test_counts"][0], new["test_counts"][1]]}
    ids = {"release": read(FLAGS / "builds.json")["release"], "trial": read(HERE / "builds.json")["trial"]}
    assert config["notebook"] == ids["release"]["notebook"]
    for name, value in (("practice.json", config), ("builds.json", ids)):
        (folder / name).write_text(json.dumps(value, indent=2) + "\n")
    stages = (FLAGS, FLAGS / "first-numbered-frame", HERE)
    patches = [(stage / "reader.patch").read_text() for stage in stages]
    named = "test_minefield_flag_balance.py"
    lines = (FLAGS / "first-numbered-frame" / named).read_text().splitlines(keepends=True)
    patches.extend(difflib.unified_diff([], lines, "/dev/null", "b/tests/" + named))
    (folder / "reader.patch").write_text("".join(patches))
    shutil.copyfile(HERE / new["test_file"], folder / new["test_file"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("study_folder", type=Path)
    cli.add_argument("--play", type=Path)
    args = cli.parse_args()
    folder = args.study_folder.resolve()
    prepare(folder)
    if args.play:
        qualify(args.play.resolve(), folder)
